# 多层 Brinson 归因报告

`BrinsonAttributionReport` 依赖一个或多个 QuantStudio `MultiLayerBrinsonModel` 节点，在 `ReportKey` 下返回独立 HTML。页面的区间筛选、层级下钻和月度归因均可离线使用。多策略报告按同一筛选日期对比，并列出各策略实际覆盖区间。

```python
from QSExt.ReportGenerator import BrinsonAttributionReport

report = BrinsonAttributionReport(
    deps={"strategies": (model,)},
    args={"Title": "策略归因", "StrategyNames": ("示例组合",)},
)
```

每层的明细展示期初权重均值、主动权重、两侧收益和三项效应。母组合贡献以母组合为计量口径，展开图中的配置、选择、交互和基准差异之和等于母组合超额。子组合使用不同基准时，可以在父层明细检查该分支的基准差异。月度表按各月独立链接，点击月份会切换到当月区间。

## 国金存档示例

在 `Scripts/国金合作/业绩归因` 目录运行，`--data-dir` 指向存有人民币口径日度资产明细和日度基金明细的目录。

```bash
python build_guojin_brinson_report.py --data-dir "$archive_dir" --output "$report_file"
```

脚本将数据映射为母组合、大类、代理指数和基金四层。各父组合的权重和区间收益按大类名称、代理指数代码或基金代码包装为 `DataFactor`，由 `BrinsonLayerSource` 读取、`BrinsonTreeSource` 组装。母组合沿用存档的大类基准权重。两层内部缺少独立的基准权重，使用实际层内权重作为参考。脚本通过 `Engine` 执行归因和报告，并核对母组合及基准的逐日收益。
