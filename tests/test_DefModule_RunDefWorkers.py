# -*- coding: utf-8 -*-
"""验证统一定义任务按实际执行截面限制并发进程数。"""
import datetime as dt
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from QSExt.DefModule.scripts import run_def


class TestRunDefWorkers(unittest.TestCase):
    def test_worker_limit_controls_engine_and_cache(self):
        """验证配置上限、最小截面和单进程模式使用一致的进程列表。"""
        dates = [dt.datetime(2026, 12, 4)]
        for requested, section_sizes, expected in (
            (8, [7], 7),
            (8, [12, 3], 3),
            (2, [7], 2),
            (0, [7], 0),
            (8, [0], 0),
        ):
            with self.subTest(requested=requested, sections=section_sizes):
                sizes = [1, *section_sizes]
                profiles = [SimpleNamespace(collect_mode="factor", factor_modules=["factor"],
                                            strategy_modules=[], proxy_tables=None) for _ in sizes]
                settings = SimpleNamespace(workers=requested, debug=False, log_level="INFO",
                                           dry_run=False, cache_dir=None, iter_profiles=lambda: profiles)
                inputs = [SimpleNamespace(IDs=["A"], SectionIDs=[str(i) for i in range(size)])
                          for size in sizes]
                storers = [([], [], [], dates, [])] + [([object()], [None], [None], dates, [])
                                                       for _ in section_sizes]

                with (
                    patch.object(run_def.DefSettings, "from_module", return_value=settings),
                    patch.object(run_def, "DefInputBuilder") as builder_cls,
                    patch.object(run_def, "_build_factor_storers", side_effect=storers),
                    patch.object(run_def, "FeatherFactorCache", wraps=run_def.FeatherFactorCache) as cache_cls,
                    patch.object(run_def, "ParallelEngine") as parallel_cls,
                    patch.object(run_def, "Engine") as serial_cls,
                ):
                    builder = builder_cls.return_value.__enter__.return_value
                    builder.resolve_dts.return_value = dates, dates
                    builder.build_for_profile.side_effect = inputs
                    run_def.main()

                engine_cls, unused_cls = (parallel_cls, serial_cls) if expected else (serial_cls, parallel_cls)
                unused_cls.assert_not_called()
                run = engine_cls.return_value.__enter__.return_value.run
                run.assert_called_once()
                pid_list = [f"0-{i}" for i in range(expected)] if expected else ["0"]
                self.assertEqual(run.call_args.args[1].PIDList, pid_list)
                self.assertEqual(cache_cls.call_args.kwargs["args"]["PIDs"], pid_list)
                self.assertEqual(settings.workers, requested)


if __name__ == "__main__":
    unittest.main()
