# -*- coding: utf-8 -*-
"""报告数据准备模块。

将评测算子的输出组织为具名结果映射，调用纯渲染入口生成报告。

用法：
    from QSExt.LLMFactor.evaluation.report import generate_eval_report

    html = generate_eval_report(
        is_output=is_output,
        oos_output=oos_output,
        scores=scores,
        decision=decision,
        factor_name="my_factor",
    )
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd

from QSExt.ReportGenerator import render_report

from QSExt.LLMFactor.evaluation.config import EvalConfig
from QSExt.LLMFactor.evaluation.decision import DecisionResult
from QSExt.LLMFactor.evaluation.scoring import FiveDimScore

__QS_Logger__ = logging.getLogger("QSR.report")

# 报告配置文件路径
_REPORT_CONFIG_PATH = Path(__file__).parent / "report_config.yaml"


def _load_report_config() -> dict:
    """加载报告布局配置。"""
    import yaml
    with open(_REPORT_CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def prepare_report_data(
    is_output: Dict[str, Any],
    oos_output: Dict[str, Any],
    scores: FiveDimScore,
    decision: DecisionResult,
    factor_name: str,
    config: Optional[EvalConfig] = None,
) -> dict[str, Any]:
    """将评测算子输出组织为具名结果映射。

    将样本内/外的 BTReport output 合并，添加评分和决策数据，
    添加评分、决策与页面元信息，供通用渲染器使用。

    Parameters
    ----------
    is_output : dict
        样本内 BTReport.backward_compute() 产出的 dict
    oos_output : dict
        样本外 BTReport.backward_compute() 产出的 dict
    scores : FiveDimScore
        五维度评分结果
    decision : DecisionResult
        入库决策结果
    factor_name : str
        因子名称
    config : EvalConfig, optional
        评测配置（用于获取报告格式等）

    Returns
    -------
    dict
        具名结果及 ``meta`` 元信息。
    """
    report_cfg = _load_report_config()

    # 合并样本内/外 output，样本内为主，样本外加 "OOS-" 前缀
    merged_output: Dict[str, Any] = {}
    for key, value in is_output.items():
        merged_output[key] = value
    for key, value in oos_output.items():
        oos_key = f"OOS-{key}" if not key.startswith("OOS-") else key
        merged_output[oos_key] = value

    merged_output["custom"] = {"scores": scores.to_dataframe(),
                               "decision": _decision_summary_to_df(decision),
                               "decision_checks": decision.to_dataframe()}
    metadata = {"factor_names": [factor_name], "factor_name": factor_name,
                "config": report_cfg}
    if config:
        metadata["is_range"] = f"{config.in_sample_start} ~ {config.in_sample_end}"
        metadata["oos_range"] = f"{config.oos_start} ~ {config.oos_end}"
    merged_output["meta"] = metadata
    return merged_output


def generate_eval_report(
    is_output: Dict[str, Any],
    oos_output: Dict[str, Any],
    scores: FiveDimScore,
    decision: DecisionResult,
    factor_name: str,
    config: Optional[EvalConfig] = None,
    fmt: str = "html",
) -> str:
    """生成完整评测报告。

    调用 QSExt 具名结果渲染入口。

    Parameters
    ----------
    is_output : dict
        样本内 BTReport output
    oos_output : dict
        样本外 BTReport output
    scores : FiveDimScore
        五维度评分
    decision : DecisionResult
        入库决策
    factor_name : str
        因子名称
    config : EvalConfig, optional
        评测配置
    fmt : str
        输出格式："html" 或 "markdown"

    Returns
    -------
    str
        完整的报告内容
    """
    report_cfg = _load_report_config()

    results = prepare_report_data(
        is_output, oos_output, scores, decision, factor_name, config,
    )
    metadata = results.pop("meta")
    report_content = render_report(results, report_cfg, metadata=metadata, fmt=fmt,
                                   strict_sources=False)

    __QS_Logger__.info(f"评测报告已生成: {factor_name} ({fmt})")
    return report_content


def _decision_summary_to_df(decision: DecisionResult) -> pd.DataFrame:
    """将决策摘要转换为 DataFrame（用于 stat_grid 展示）。"""
    return pd.DataFrame({
        "决策": [decision.decision],
        "决策原因": [decision.reason],
        "因子类型": [decision.factor_type],
    })
