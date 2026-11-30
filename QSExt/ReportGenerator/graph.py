"""计算图中的通用报告节点。"""

from pydantic import Field, model_validator

from QuantStudio.BackTest.BackTestModel import ReportNode
from QuantStudio.Core.Input import DependencyModel
from QuantStudio.Core.Node import Node

from .composition import render_report


class GraphReport(ReportNode):
    """把一组计算结果按具名来源渲染为报告。"""

    class __QS_DepClass__(DependencyModel):
        results: tuple[Node, ...] = Field(title="分析结果节点")

    class __QS_ArgClass__(ReportNode.__QS_ArgClass__):
        Name: str = Field(default="计算图报告", frozen=True, title="名称")
        SourceNames: tuple[str, ...] = Field(title="与结果节点顺序对应的输入名")
        Layout: dict = Field(title="报告布局")
        Metadata: dict = Field(default_factory=dict, title="页面元信息")
        OutputFormat: str = Field(default="html", title="输出格式")
        ChartEngine: str = Field(default="plotly", title="图表引擎")

        @model_validator(mode="after")
        def _validate_names(self):
            if not self.SourceNames or any(not name or name == "meta" for name in self.SourceNames):
                raise ValueError("报告输入名不能为空或 meta")
            if len(set(self.SourceNames)) != len(self.SourceNames):
                raise ValueError("报告输入名不能重复")
            return self

    def backward_compute(self, path, bwd_data_list, context, local_context=None):
        """按输入名绑定执行结果，并生成报告内容。"""
        names = self.Args.SourceNames
        if len(names) != len(bwd_data_list):
            raise ValueError("报告输入名数量与分析结果数量不一致")
        results = dict(zip(names, bwd_data_list))
        content = render_report(results, self.Args.Layout, metadata=self.Args.Metadata,
                                fmt=self.Args.OutputFormat, chart_engine=self.Args.ChartEngine)
        return {self.Args.ReportKey: content}
