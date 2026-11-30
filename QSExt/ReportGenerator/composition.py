"""计算图报告的纯渲染入口。

分析节点由计算图负责构造和执行；此模块只读取具名结果并生成页面。
布局中的 ``data.source`` 使用输入名，``data.key`` 选择该结果中的字段。
"""

from collections.abc import Mapping
from typing import Any

from QSExt.ReportGenerator.layout import LayoutRenderer
from QSExt.ReportGenerator.themes.base import Theme


class _ResultContext:
    """为现有布局组件提供具名结果查询。"""

    def __init__(self, results: Mapping[str, Any], metadata: Mapping[str, Any]):
        self._results = results
        self._metadata = metadata

    def get(self, source: str, key: str | list | tuple | None = None) -> Any:
        """按输入名和可选字段路径读取结果。"""
        value = self._metadata if source == "meta" else self._results.get(source)
        if key is None:
            return value
        for part in key if isinstance(key, (list, tuple)) else (key,):
            if isinstance(value, Mapping):
                value = value.get(part)
            elif isinstance(value, (list, tuple)) and isinstance(part, int) and 0 <= part < len(value):
                value = value[part]
            else:
                return None
        return value


def render_report(results: Mapping[str, Any], layout: dict, *,
                  metadata: Mapping[str, Any] | None = None,
                  fmt: str = "html", chart_engine: str = "plotly",
                  strict_sources: bool = True) -> str:
    """渲染具名计算结果。

    Args:
        results: 输入名到已执行结果的映射。
        layout: 报告布局，可传完整配置或其中的 ``report`` 段。
        metadata: 页面元信息，如 ``factor_names`` 和 ``factor_info``。
        fmt: ``html`` 或 ``markdown``。
        chart_engine: ``plotly`` 或 ``matplotlib``。
        strict_sources: 是否拒绝布局引用未提供的结果；可选章节可设为 ``False``。

    Returns:
        完整报告内容。

    Raises:
        ValueError: 格式或数据源引用无效。
    """
    if fmt not in ("html", "markdown"):
        raise ValueError(f"不支持的报告格式: {fmt}")
    if chart_engine not in ("plotly", "matplotlib"):
        raise ValueError(f"不支持的图表引擎: {chart_engine}")
    report = layout.get("report", layout)
    if not isinstance(report, dict):
        raise ValueError("报告布局必须是对象")

    def check(node: dict) -> None:
        reference = node.get("data", {})
        if isinstance(reference, dict) and "source" in reference:
            source = reference["source"]
            if strict_sources and source != "meta" and source not in results:
                raise ValueError(f"报告布局引用了未连接的结果: {source}")
        for child in node.get("children", []) or node.get("params", {}).get("children", []):
            check(child)

    for node in ([report["header"]] if report.get("header") else []) + report.get("sections", []):
        check(node)
    meta = {"factor_names": ["未知"], **(metadata or {})}
    return LayoutRenderer().render(report, _ResultContext(results, meta), Theme(), fmt,
                                   global_params={"engine": chart_engine})
