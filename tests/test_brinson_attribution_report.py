"""验证多策略 Brinson 报告的计算图结果及安全的内嵌数据。"""

import json
import re
import unittest

import pandas as pd

from QSExt.ReportGenerator import BrinsonAttributionReport
from QuantStudio.BackTest.BackTestModel import BTNode
from QuantStudio.BackTest.PerformanceAnalysis.api import MultiLayerBrinsonModel
from QuantStudio.Core.CalcEngine import Engine
from QuantStudio.Core.Input import EmptyDependencies
from QuantStudio.Core.Node import Context, DTLocalContext


class Source(BTNode):
    """返回可复算的一期数据。"""

    __QS_DepClass__ = EmptyDependencies

    def backward_compute(self, path, inputs, context, local_context=None):
        return pd.DataFrame({"start_date": ["2026-01-02"], "end_date": ["2026-01-05"],
                             "parent_id": ["root"], "child_id": ["asset"], "p_weight": [1.],
                             "bmk_weight": [1.], "p_return": [.04], "bmk_return": [.01]})


class TestBrinsonAttributionReport(unittest.TestCase):
    """确认报告按依赖顺序输出每个策略。"""

    def test_named_report_with_embedded_data(self):
        label = '</script><script>throw Error("bad")</script>'
        model = MultiLayerBrinsonModel(deps={"source": Source()}, args={"NodeLabels": {"asset": label}})
        report = BrinsonAttributionReport(deps={"strategies": (model, model)}, args={
            "StrategyNames": ("策略甲", "策略乙"), "Title": "归因 __QS_BRINSON_DATA__", "ReportKey": "BrinsonHTML",
        })
        request = DTLocalContext(DTs=[pd.Timestamp("2026-01-05")])
        result, = Engine().run([report], Context(), fwd_data_list=[request])
        page = result["BrinsonHTML"]
        self.assertNotIn(label, page)
        self.assertIn("<title>归因 __QS_BRINSON_DATA__</title>", page)
        payload = json.loads(re.search(r'id="brinson-data">(.*?)</script>', page).group(1))
        self.assertEqual([entry["name"] for entry in payload["strategies"]], ["策略甲", "策略乙"])
        strategy = payload["strategies"][0]
        self.assertEqual(strategy["nodes"], [[None, "root"], [0, label]])
        self.assertEqual(strategy["returns"], [[0, 0, .04, .01]])
        self.assertAlmostEqual(strategy["effects"][0][8], .03)


if __name__ == "__main__":
    unittest.main()
