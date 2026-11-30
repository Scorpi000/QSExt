"""计算图报告：具名结果、布局渲染与报告注册。"""

from .core import register_reports_to_db
from .composition import render_report
from .graph import GraphReport

__all__ = ["GraphReport", "render_report", "register_reports_to_db"]
