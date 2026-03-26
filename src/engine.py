"""
核心分析引擎模块 - 全量分析编排

整合数据加载、特征工程、评分计算和报告生成，提供完整的排班公平感分析流程。
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from .data_models import (
    AttritionRecord,
    ComplaintRecord,
    SchedulingRecord,
)
from .features import (
    compute_burnout_risk_score,
    compute_intra_group_inequality,
    compute_monthly_fairness_trend,
    compute_monthly_fairness_by_nurse,
    compute_quarterly_fairness_trend,
    compute_trend_direction,
    detect_fairness_changepoint,
    get_consecutive_workdays_per_nurse,
    get_holiday_shifts_per_nurse,
    get_high_risk_departments,
    get_high_risk_nurses,
    get_shift_type_counts_per_nurse,
    get_total_hours_per_nurse,
    get_unfairness_nurses,
    get_weekly_hours_distribution,
    group_nurses_by_department,
)
from .features.burnout import compute_attrition_risk_score, compute_complaint_rate_per_nurse


def orchestrate_full_analysis(
    scheduling_records: List[SchedulingRecord],
    complaint_records: List[ComplaintRecord],
    attrition_records: List[AttritionRecord],
    output_dir: str = "./output",
    include_trends: bool = True,
    include_burnout: bool = True,
) -> Dict[str, Any]:
    """全量分析主流程编排函数

    串联数据加载、特征工程、评分计算、报告生成，返回完整分析结果。

    Args:
        scheduling_records: 排班记录列表
        complaint_records: 投诉记录列表
        attrition_records: 离职记录列表
        output_dir: 输出目录路径
        include_trends: 是否包含时序趋势分析
        include_burnout: 是否包含倦怠风险分析

    Returns:
        包含所有分析结果的字典
    """
    result = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "record_counts": {
                "scheduling": len(scheduling_records),
                "complaints": len(complaint_records),
                "attrition": len(attrition_records),
            },
            "nurses": len(set(r.nurse_id for r in scheduling_records)) if scheduling_records else 0,
            "departments": len(set(r.department for r in scheduling_records)) if scheduling_records else 0,
        },
        "workload_stats": {},
        "fairness_analysis": {},
        "trend_analysis": {},
        "burnout_analysis": {},
    }

    if not scheduling_records:
        return result

    # 1. 工时统计
    result["workload_stats"] = _compute_workload_stats(scheduling_records)

    # 2. 公平感分析
    fairness_df, group_summary = compute_intra_group_inequality(scheduling_records)
    result["fairness_analysis"] = _format_fairness_analysis(
        fairness_df, group_summary, scheduling_records
    )

    # 3. 时序趋势分析
    if include_trends:
        result["trend_analysis"] = _compute_trend_analysis(
            scheduling_records, fairness_df
        )

    # 4. 倦怠风险分析
    if include_burnout:
        result["burnout_analysis"] = _compute_burnout_analysis(
            scheduling_records, complaint_records, attrition_records, fairness_df
        )

    # 5. 保存JSON结果
    _save_json_results(result, output_dir)

    return result


def _compute_workload_stats(
    scheduling_records: List[SchedulingRecord],
) -> Dict[str, Any]:
    """计算工时统计特征"""
    # 总工时
    total_hours = get_total_hours_per_nurse(scheduling_records)

    # 班次类型统计
    shift_counts = get_shift_type_counts_per_nurse(scheduling_records)

    # 节假日/周末值班
    holiday_shifts = get_holiday_shifts_per_nurse(scheduling_records)

    # 连续值班
    consecutive = get_consecutive_workdays_per_nurse(scheduling_records)

    # 周工时分布
    weekly_dist = get_weekly_hours_distribution(scheduling_records)

    # 合并所有统计
    merged = total_hours.copy()
    for df in [shift_counts, holiday_shifts, consecutive, weekly_dist]:
        merged = pd.merge(merged, df, on="nurse_id", how="outer")

    # 填充缺失值
    merged = merged.fillna(0)

    return {
        "per_nurse": json.loads(merged.to_json(orient="records")),
        "summary": {
            "total_hours": float(merged["total_hours"].sum()),
            "avg_hours_per_nurse": float(merged["total_hours"].mean()),
            "max_hours": float(merged["total_hours"].max()),
            "min_hours": float(merged["total_hours"].min()),
            "std_hours": float(merged["total_hours"].std()) if len(merged) > 1 else 0,
        },
    }


def _format_fairness_analysis(
    fairness_df: pd.DataFrame,
    group_summary: pd.DataFrame,
    scheduling_records: List[SchedulingRecord],
) -> Dict[str, Any]:
    """格式化公平感分析结果"""
    # 护士视角
    unfairness_df = get_unfairness_nurses(fairness_df, threshold=60)

    # 科室视角
    group_mapping = group_nurses_by_department(scheduling_records)

    return {
        "per_nurse": json.loads(fairness_df.to_json(orient="records")),
        "per_group": json.loads(group_summary.to_json(orient="records")),
        "high_risk_nurses": json.loads(unfairness_df.to_json(orient="records")) if not unfairness_df.empty else [],
        "summary": {
            "avg_fairness_score": float(fairness_df["fairness_score"].mean()) if not fairness_df.empty else 0,
            "min_fairness_score": float(fairness_df["fairness_score"].min()) if not fairness_df.empty else 0,
            "max_fairness_score": float(fairness_df["fairness_score"].max()) if not fairness_df.empty else 0,
            "high_risk_count": int((fairness_df["fairness_score"] < 60).sum()) if not fairness_df.empty else 0,
            "total_nurses": len(fairness_df),
        },
    }


def _compute_trend_analysis(
    scheduling_records: List[SchedulingRecord],
    fairness_df: pd.DataFrame,
) -> Dict[str, Any]:
    """计算时序趋势分析"""
    if fairness_df.empty:
        return {}

    # 月度趋势
    monthly_trend = compute_monthly_fairness_trend(scheduling_records, fairness_df)

    # 季度趋势
    quarterly_trend = compute_quarterly_fairness_trend(scheduling_records, fairness_df)

    # 突变点检测
    changepoints = detect_fairness_changepoint(monthly_trend)

    # 整体趋势方向
    overall_trend = compute_trend_direction(monthly_trend)

    # 恶化最快的科室
    from .features import get_top_decline_departments
    top_decline = get_top_decline_departments(scheduling_records, fairness_df, top_n=3)

    return {
        "monthly": json.loads(monthly_trend.to_json(orient="records")) if not monthly_trend.empty else [],
        "quarterly": json.loads(quarterly_trend.to_json(orient="records")) if not quarterly_trend.empty else [],
        "changepoints": changepoints,
        "overall_trend": overall_trend,
        "top_decline_departments": json.loads(top_decline.to_json(orient="records")) if not top_decline.empty else [],
    }


def _compute_burnout_analysis(
    scheduling_records: List[SchedulingRecord],
    complaint_records: List[ComplaintRecord],
    attrition_records: List[AttritionRecord],
    fairness_df: pd.DataFrame,
) -> Dict[str, Any]:
    """计算倦怠风险分析"""
    # 综合倦怠风险
    burnout_df = compute_burnout_risk_score(
        scheduling_records, complaint_records, attrition_records
    )

    # 高风险护士
    high_risk_nurses = get_high_risk_nurses(burnout_df, threshold=70)

    # 高风险科室
    high_risk_depts = get_high_risk_departments(scheduling_records, burnout_df)

    # 风险分布统计
    risk_distribution = burnout_df["risk_level"].value_counts().to_dict() if not burnout_df.empty else {}

    return {
        "per_nurse": json.loads(burnout_df.to_json(orient="records")) if not burnout_df.empty else [],
        "high_risk_nurses": json.loads(high_risk_nurses.to_json(orient="records")) if not high_risk_nurses.empty else [],
        "high_risk_departments": json.loads(high_risk_depts.to_json(orient="records")) if not high_risk_depts.empty else [],
        "risk_distribution": risk_distribution,
        "summary": {
            "avg_burnout_score": float(burnout_df["burnout_risk_score"].mean()) if not burnout_df.empty else 0,
            "high_risk_count": len(high_risk_nurses),
            "high_risk_dept_count": int((high_risk_depts["risk_level"] == "高风险").sum()) if not high_risk_depts.empty else 0,
        },
    }


def _save_json_results(result: Dict[str, Any], output_dir: str) -> None:
    """保存JSON结果到输出目录"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 公平感报告
    fairness_report = {
        "report_type": "fairness_analysis",
        "metadata": result["metadata"],
        "workload_stats": result["workload_stats"],
        "fairness_analysis": result["fairness_analysis"],
        "trend_analysis": result.get("trend_analysis", {}),
    }
    with open(output_path / "fairness_report.json", "w", encoding="utf-8") as f:
        json.dump(fairness_report, f, ensure_ascii=False, indent=2)

    # 倦怠风险报告
    if result.get("burnout_analysis"):
        burnout_report = {
            "report_type": "burnout_warning",
            "metadata": result["metadata"],
            "burnout_analysis": result["burnout_analysis"],
        }
        with open(output_path / "burnout_warnings.json", "w", encoding="utf-8") as f:
            json.dump(burnout_report, f, ensure_ascii=False, indent=2)

    # 综合结果
    with open(output_path / "full_analysis_result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


def generate_fairness_report(
    scheduling_records: List[SchedulingRecord],
    output_dir: str = "./output",
) -> str:
    """生成公平感分析报告

    Args:
        scheduling_records: 排班记录列表
        output_dir: 输出目录

    Returns:
        报告文件路径
    """
    result = orchestrate_full_analysis(
        scheduling_records=scheduling_records,
        complaint_records=[],
        attrition_records=[],
        output_dir=output_dir,
        include_trends=True,
        include_burnout=False,
    )

    return str(Path(output_dir) / "fairness_report.json")


def generate_burnout_warning_report(
    scheduling_records: List[SchedulingRecord],
    complaint_records: List[ComplaintRecord],
    attrition_records: List[AttritionRecord],
    output_dir: str = "./output",
) -> str:
    """生成倦怠风险告警报告

    Args:
        scheduling_records: 排班记录列表
        complaint_records: 投诉记录列表
        attrition_records: 离职记录列表
        output_dir: 输出目录

    Returns:
        报告文件路径
    """
    result = orchestrate_full_analysis(
        scheduling_records=scheduling_records,
        complaint_records=complaint_records,
        attrition_records=attrition_records,
        output_dir=output_dir,
        include_trends=True,
        include_burnout=True,
    )

    return str(Path(output_dir) / "burnout_warnings.json")


def get_nurse_individual_report(
    nurse_id: str,
    scheduling_records: List[SchedulingRecord],
    complaint_records: List[ComplaintRecord],
    attrition_records: List[AttritionRecord],
) -> Dict[str, Any]:
    """生成单个护士的详细报告

    Args:
        nurse_id: 护士ID
        scheduling_records: 排班记录列表
        complaint_records: 投诉记录列表
        attrition_records: 离职记录列表

    Returns:
        包含该护士详细信息的字典
    """
    # 筛选该护士的排班记录
    nurse_scheduling = [r for r in scheduling_records if r.nurse_id == nurse_id]
    nurse_complaints = [c for c in complaint_records if c.nurse_id == nurse_id]
    nurse_attrition = [a for a in attrition_records if a.nurse_id == nurse_id]

    if not nurse_scheduling:
        return {"error": f"未找到护士ID为 {nurse_id} 的记录"}

    # 获取该护士的公平感评分
    fairness_df, _ = compute_intra_group_inequality(scheduling_records)
    nurse_fairness = fairness_df[fairness_df["nurse_id"] == nurse_id]

    # 工时统计
    total_hours = get_total_hours_per_nurse(nurse_scheduling)
    shift_counts = get_shift_type_counts_per_nurse(nurse_scheduling)
    holiday_shifts = get_holiday_shifts_per_nurse(nurse_scheduling)
    consecutive = get_consecutive_workdays_per_nurse(nurse_scheduling)
    weekly_dist = get_weekly_hours_distribution(nurse_scheduling)

    # 倦怠风险
    burnout_df = compute_burnout_risk_score(
        nurse_scheduling, nurse_complaints, nurse_attrition
    )
    nurse_burnout = burnout_df[burnout_df["nurse_id"] == nurse_id]

    # 月度趋势
    monthly_fairness = compute_monthly_fairness_by_nurse(
        scheduling_records, fairness_df
    )
    nurse_monthly = monthly_fairness[monthly_fairness["nurse_id"] == nurse_id]

    return {
        "nurse_id": nurse_id,
        "department": nurse_scheduling[0].department if nurse_scheduling else "未知",
        "record_count": len(nurse_scheduling),
        "date_range": {
            "start": min(r.date for r in nurse_scheduling).isoformat() if nurse_scheduling else None,
            "end": max(r.date for r in nurse_scheduling).isoformat() if nurse_scheduling else None,
        },
        "workload": {
            "total_hours": float(total_hours["total_hours"].sum()) if not total_hours.empty else 0,
            "shift_counts": json.loads(shift_counts.to_json(orient="records"))[0] if not shift_counts.empty else {},
            "holiday_shifts": int(holiday_shifts["holiday_shifts"].sum()) if not holiday_shifts.empty else 0,
            "weekend_shifts": int(holiday_shifts["weekend_shifts"].sum()) if not holiday_shifts.empty else 0,
            "max_consecutive_days": int(consecutive["max_consecutive_days"].max()) if not consecutive.empty else 0,
            "weekly_avg_hours": float(weekly_dist["weekly_avg_hours"].mean()) if not weekly_dist.empty else 0,
        },
        "fairness": json.loads(nurse_fairness.to_json(orient="records"))[0] if not nurse_fairness.empty else {},
        "burnout": json.loads(nurse_burnout.to_json(orient="records"))[0] if not nurse_burnout.empty else {},
        "monthly_trend": json.loads(nurse_monthly.to_json(orient="records")) if not nurse_monthly.empty else [],
        "complaints": [
            {"date": c.date.isoformat(), "type": c.complaint_type, "description": c.description}
            for c in nurse_complaints
        ],
    }


def export_to_csv(
    analysis_result: Dict[str, Any],
    output_dir: str = "./output",
) -> Tuple[str, str]:
    """导出分析结果为CSV格式

    Args:
        analysis_result: orchestrate_full_analysis 返回的结果
        output_dir: 输出目录

    Returns:
        Tuple(公平感CSV路径, 倦怠风险CSV路径)
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    fairness_csv_path = output_path / "fairness_scores.csv"
    burnout_csv_path = output_path / "burnout_scores.csv"

    # 导出公平感评分
    fairness_df = pd.DataFrame(analysis_result["fairness_analysis"].get("per_nurse", []))
    if not fairness_df.empty:
        fairness_df.to_csv(fairness_csv_path, index=False, encoding="utf-8")

    # 导出倦怠风险
    burnout_df = pd.DataFrame(analysis_result["burnout_analysis"].get("per_nurse", []))
    if not burnout_df.empty:
        burnout_df.to_csv(burnout_csv_path, index=False, encoding="utf-8")

    return str(fairness_csv_path), str(burnout_csv_path)


def export_to_markdown(
    analysis_result: Dict[str, Any],
    output_dir: str = "./output",
) -> str:
    """导出分析结果为Markdown格式报告

    Args:
        analysis_result: orchestrate_full_analysis 返回的结果
        output_dir: 输出目录

    Returns:
        Markdown报告文件路径
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    report_path = output_path / "fairness_report.md"

    md_lines = [
        "# 护理排班公平感分析报告",
        "",
        f"生成时间: {analysis_result['metadata']['generated_at']}",
        "",
        "## 数据概览",
        "",
        f"- 排班记录: {analysis_result['metadata']['record_counts']['scheduling']} 条",
        f"- 投诉记录: {analysis_result['metadata']['record_counts']['complaints']} 条",
        f"- 离职记录: {analysis_result['metadata']['record_counts']['attrition']} 条",
        f"- 护士总数: {analysis_result['metadata']['nurses']} 人",
        f"- 科室总数: {analysis_result['metadata']['departments']} 个",
        "",
    ]

    # 公平感汇总
    fairness_summary = analysis_result["fairness_analysis"].get("summary", {})
    if fairness_summary:
        md_lines.extend([
            "## 公平感评分汇总",
            "",
            f"- 平均公平感评分: {fairness_summary.get('avg_fairness_score', 0):.1f}",
            f"- 最高评分: {fairness_summary.get('max_fairness_score', 0):.1f}",
            f"- 最低评分: {fairness_summary.get('min_fairness_score', 0):.1f}",
            f"- 高风险护士数: {fairness_summary.get('high_risk_count', 0)} 人",
            "",
        ])

    # 倦怠风险汇总
    burnout_summary = analysis_result["burnout_analysis"].get("summary", {})
    if burnout_summary:
        md_lines.extend([
            "## 倦怠风险汇总",
            "",
            f"- 平均倦怠风险评分: {burnout_summary.get('avg_burnout_score', 0):.1f}",
            f"- 高风险护士数: {burnout_summary.get('high_risk_count', 0)} 人",
            f"- 高风险科室数: {burnout_summary.get('high_risk_dept_count', 0)} 个",
            "",
        ])

    # 趋势分析
    trend = analysis_result.get("trend_analysis", {})
    if trend.get("overall_trend"):
        t = trend["overall_trend"]
        md_lines.extend([
            "## 整体趋势",
            "",
            f"- 趋势方向: {t.get('trend_direction', '未知')}",
            f"- 斜率: {t.get('slope', 0):.3f}",
            f"- 早期平均分: {t.get('earlier_avg', 0):.1f}",
            f"- 近期平均分: {t.get('recent_avg', 0):.1f}",
            f"- 变化幅度: {t.get('change', 0):+.1f}",
            "",
        ])

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    return str(report_path)