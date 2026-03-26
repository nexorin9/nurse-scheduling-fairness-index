"""
特征工程模块

包含个人工时统计、组内公平性计算、时间序列趋势分析、倦怠风险预警等功能。
"""

from .workload import (
    get_total_hours_per_nurse,
    get_shift_type_counts_per_nurse,
    get_holiday_shifts_per_nurse,
    get_consecutive_workdays_per_nurse,
    get_weekly_hours_distribution,
)

from .fairness import (
    group_nurses_by_department,
    compute_group_mean_hours,
    compute_deviation_from_group_mean,
    compute_fairness_score,
    get_group_fairness_summary,
    get_unfairness_nurses,
    compute_intra_group_inequality,
)

from .trends import (
    compute_monthly_fairness_trend,
    compute_monthly_fairness_by_nurse,
    detect_fairness_changepoint,
    compute_trend_direction,
    get_top_decline_departments,
    compute_quarterly_fairness_trend,
)

from .burnout import (
    compute_complaint_rate_per_nurse,
    compute_attrition_risk_score,
    compute_workload_risk_score,
    compute_burnout_risk_score,
    get_high_risk_nurses,
    get_high_risk_departments,
)

__all__ = [
    "get_total_hours_per_nurse",
    "get_shift_type_counts_per_nurse",
    "get_holiday_shifts_per_nurse",
    "get_consecutive_workdays_per_nurse",
    "get_weekly_hours_distribution",
    "group_nurses_by_department",
    "compute_group_mean_hours",
    "compute_deviation_from_group_mean",
    "compute_fairness_score",
    "get_group_fairness_summary",
    "get_unfairness_nurses",
    "compute_intra_group_inequality",
    "compute_monthly_fairness_trend",
    "compute_monthly_fairness_by_nurse",
    "detect_fairness_changepoint",
    "compute_trend_direction",
    "get_top_decline_departments",
    "compute_quarterly_fairness_trend",
    "compute_complaint_rate_per_nurse",
    "compute_attrition_risk_score",
    "compute_workload_risk_score",
    "compute_burnout_risk_score",
    "get_high_risk_nurses",
    "get_high_risk_departments",
]