"""从多层 Brinson 节点的结果生成自包含 HTML 报告。"""

from functools import cache
from html import escape
from importlib.resources import files
import json
import re

import pandas as pd
from pydantic import Field, model_validator

from QuantStudio.BackTest.BackTestModel import ReportNode
from QuantStudio.BackTest.PerformanceAnalysis.MultiLayerBrinson import MultiLayerBrinsonModel
from QuantStudio.Core.Input import DependencyModel


def _strategy_payload(result, name):
    """把数据和全区间 Carino 加权项编码为紧凑数组。"""
    nodes = result["nodes"]
    indices = {node["id"]: pos for pos, node in enumerate(nodes)}
    returns = result["daily_returns"]
    root_returns = returns.loc[returns.node_id.eq(result["root_id"])].set_index("end_date")
    dates = {date: pos for pos, date in enumerate(root_returns.index)}
    returns = returns.assign(date=returns.end_date.map(dates), node=returns.node_id.map(indices))
    effects = result["daily_effects"].assign(
        date=lambda frame: frame.end_date.map(dates), parent=lambda frame: frame.parent_id.map(indices),
        child=lambda frame: frame.child_id.map(indices),
    )
    local = ["allocation", "selection", "interaction"]
    root = ["root_branch", "root_allocation", "root_selection", "root_interaction", "root_benchmark_basis"]
    local_index = pd.MultiIndex.from_frame(effects[["parent_id", "end_date"]])
    links = returns.set_index(["node_id", "end_date"]).link_factor
    effects[local] = effects[local].mul(links.reindex(local_index).to_numpy(), axis=0)
    effects[root] = effects[root].mul(effects.end_date.map(root_returns.link_factor), axis=0)
    return {
        "name": name,
        "dates": [str(value.date()) for value in root_returns.index],
        "starts": [str(value.date()) for value in root_returns.start_date],
        "nodes": [[indices.get(node["parent_id"]), node["label"]] for node in nodes],
        "returns": returns[["date", "node", "portfolio", "benchmark"]].values.tolist(),
        "effects": effects[["date", "parent", "child", "p_weight", "bmk_weight", "p_return", "bmk_return",
                            *local, *root]].values.tolist(),
    }


@cache
def _template():
    return files(__package__).joinpath("brinson_report.html").read_text(encoding="utf-8")


class BrinsonAttributionReport(ReportNode):
    """按策略和组合节点展示本层归因及对母组合的贡献。"""

    class __QS_DepClass__(DependencyModel):
        strategies: tuple[MultiLayerBrinsonModel, ...] = Field(min_length=1, title="多层 Brinson 归因节点")

    class __QS_ArgClass__(ReportNode.__QS_ArgClass__):
        Name: str = Field(default="多层 Brinson 归因报告", frozen=True, title="名称")
        Title: str = Field(default="多层 Brinson 归因", frozen=True, title="报告标题")
        StrategyNames: tuple[str, ...] = Field(default=(), frozen=True, title="策略显示名称")
        Notes: tuple[str, ...] = Field(default=(), frozen=True, title="数据口径说明")

        @model_validator(mode="after")
        def _validate_names(self):
            if any(not name.strip() for name in self.StrategyNames) or len(set(self.StrategyNames)) != len(self.StrategyNames):
                raise ValueError("策略名称不得为空或重复")
            return self

    __QS_ParallelBroadcast__ = True

    def backward_compute(self, path, inputs, context, local_context=None):
        """将具名策略结果内嵌到报告，并依照 ReportKey 返回。"""
        results = inputs.strategies
        names = self.Args.StrategyNames or tuple(result["nodes"][0]["label"] for result in results)
        if len(names) != len(results) or len(set(names)) != len(names):
            raise ValueError("每个归因节点都需要一个唯一的策略名称")
        payload = {
            "notes": self.Args.Notes,
            "strategies": [_strategy_payload(result, name) for result, name in zip(results, names)],
        }
        data = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        data = data.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
        values = {"TITLE": escape(self.Args.Title), "DATA": data}
        html = re.sub(r"__QS_BRINSON_(TITLE|DATA)__", lambda match: values[match[1]], _template())
        return {self.Args.ReportKey: html}
