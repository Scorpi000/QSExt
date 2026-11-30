"""计算图报告的具名输入和渲染契约。"""

from copy import deepcopy

import pandas as pd
import pytest

from QSExt.ReportGenerator.composition import render_report
from QSExt.ReportGenerator.graph import GraphReport
from QuantStudio.Core.Input import EmptyDependencies
from QuantStudio.Core.Node import Node


class ResultNode(Node):
    """提供固定结果的测试节点。"""

    __QS_DepClass__ = EmptyDependencies

    def backward_compute(self, path, bwd_data_list, context, local_context=None):
        """返回简化的结果。"""
        return {"统计数据": pd.DataFrame({"收益": [0.2]}, index=["组合"])}


def _layout():
    return {"page_title": "{factor_name} 报告", "sections": [{"title": "绩效",
        "children": [{"component": "data_table", "data": {"source": "performance", "key": "统计数据"}}]}]}


def test_named_results_render_without_mutating_layout():
    """报告按输入名读取数据，布局可复用。"""
    source = ResultNode()
    layout = _layout()
    original = deepcopy(layout)
    node = GraphReport(deps={"results": (source,)}, args={"SourceNames": ("performance",),
        "Layout": layout, "Metadata": {"factor_names": ["动量"]}})
    result = node.backward_compute([], [source.backward_compute([], [], None)], None)
    assert "动量 报告" in result["Report"]
    assert "绩效" in result["Report"]
    assert "收益" in result["Report"]
    assert layout == original
    markdown = render_report({"performance": source.backward_compute([], [], None)}, layout,
                             metadata={"factor_names": ["动量"]}, fmt="markdown")
    assert "# 动量 报告" in markdown and "收益" in markdown


def test_unconnected_source_and_duplicate_names_fail_explicitly():
    """错误输入应给出明确错误，而非静默跳过整节。"""
    with pytest.raises(ValueError, match="未连接的结果"):
        render_report({}, _layout())
    source = ResultNode()
    with pytest.raises(ValueError, match="不能重复"):
        GraphReport(deps={"results": (source, source)}, args={"SourceNames": ("same", "same"),
            "Layout": _layout()})
