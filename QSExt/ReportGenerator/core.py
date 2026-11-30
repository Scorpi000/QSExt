"""报告文件注册和内置渲染组件登记。"""

import logging
import os


def register_reports_to_db(result: dict, factor_qsids: list[str], output_dir: str,
                           report_key: str = "Report", output_format: str = "html",
                           bt_qsid: str | None = None, scenario_name: str | None = None) -> str:
    """保存图报告结果并登记到 QSGraphDB。

    Args:
        result: 含报告内容的计算图节点结果。
        factor_qsids: 关联因子的 QSID。
        output_dir: 输出目录。
        report_key: 结果中的报告字段。
        output_format: ``html`` 或 ``markdown``。
        bt_qsid: 关联回测 QSID。
        scenario_name: 报告名称。

    Returns:
        注册成功的报告 ID，未注册时返回空字符串。
    """
    from QSExt.QSRegistry.QSGraphDB import QSGraphDB

    content = result.get(report_key, "")
    if not content:
        return ""
    if output_format not in ("html", "markdown"):
        raise ValueError(f"不支持的报告格式: {output_format}")
    os.makedirs(output_dir, exist_ok=True)
    suffix = "md" if output_format == "markdown" else "html"
    filepath = os.path.join(output_dir, f"{scenario_name or 'report'}.{suffix}")
    with open(filepath, "w", encoding="utf-8") as target:
        target.write(content)

    try:
        graph_db = QSGraphDB()
        graph_db.connect()
        return graph_db.storeReport(
            report_path=filepath, factor_qsids=[item for item in factor_qsids if item],
            bt_qsid=bt_qsid, scenario_name=scenario_name,
            name=f"{scenario_name or 'report'} - {output_format.upper()} 报告")
    except Exception as error:
        logging.getLogger("QS.ReportGenerator").warning("注册报告到图数据库失败: %s", error)
        return ""


def _register_builtin_components() -> None:
    """登记布局渲染所需的组件。"""
    from .components.registry import ComponentRegistry
    from .components.chart import Chart
    from .components.data_table import DataTable
    from .components.stat_grid import StatGrid
    from .components.factor_summary import FactorSummary
    from .components.section import Section

    for name, component in (("chart", Chart), ("data_table", DataTable),
                            ("stat_grid", StatGrid), ("factor_summary", FactorSummary),
                            ("section", Section)):
        ComponentRegistry.register(name, component)


_register_builtin_components()
