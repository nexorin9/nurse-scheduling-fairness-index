"""
特征工程模块 - 时间序列趋势分析

基于时间序列分析排班公平性的月度/季度趋势，识别公平感恶化或改善的时间节点。
"""

from typing import Dict, List, Optional, Tuple

import pandas as pd
import numpy as np
from scipy import stats

from ..data_models import SchedulingRecord


def compute_monthly_fairness_trend(
    scheduling_records: List[SchedulingRecord],
    fairness_df: pd.DataFrame
) -> pd.DataFrame:
    """计算月度公平感趋势

    Args:
        scheduling_records: 排班记录列表
        fairness_df: 公平感评分DataFrame，包含 nurse_id, group_name, fairness_score

    Returns:
        DataFrame，列: year_month, group_name, avg_fairness_score, nurse_count
    """
    if not scheduling_records or fairness_df.empty:
        return pd.DataFrame(columns=["year_month", "group_name", "avg_fairness_score", "nurse_count"])

    from .workload import get_shift_hours

    # 构建护士ID到科室的映射
    nurse_to_group: Dict[str, str] = {}
    for _, row in fairness_df.iterrows():
        nurse_to_group[row["nurse_id"]] = row["group_name"]

    # 计算每位护士每月的总工时
    monthly_nurse_hours = []
    for rec in scheduling_records:
        year_month = rec.date.strftime("%Y-%m")
        nurse_id = rec.nurse_id
        group_name = nurse_to_group.get(nurse_id)
        if group_name:
            monthly_nurse_hours.append({
                "year_month": year_month,
                "nurse_id": nurse_id,
                "group_name": group_name,
                "hours": get_shift_hours(rec.shift_type)
            })

    if not monthly_nurse_hours:
        return pd.DataFrame(columns=["year_month", "group_name", "avg_fairness_score", "nurse_count"])

    df = pd.DataFrame(monthly_nurse_hours)

    # 按年月和护士汇总工时
    nurse_monthly = df.groupby(["year_month", "nurse_id", "group_name"])["hours"].sum().reset_index()
    nurse_monthly.columns = ["year_month", "nurse_id", "group_name", "monthly_hours"]

    # 按年月和组计算组内统计
    group_stats = nurse_monthly.groupby(["year_month", "group_name"]).agg(
        nurse_count=("nurse_id", "count"),
        group_mean_hours=("monthly_hours", "mean"),
        group_std_hours=("monthly_hours", lambda x: x.std() if len(x) > 1 else 0)
    ).reset_index()

    # 合并回每位护士
    nurse_with_stats = nurse_monthly.merge(
        group_stats[["year_month", "group_name", "group_mean_hours", "group_std_hours"]],
        on=["year_month", "group_name"]
    )

    # 计算每位护士的偏离度和公平感评分
    def calc_nurse_monthly_fairness(row):
        if row["group_mean_hours"] == 0:
            return 50.0
        deviation = (row["monthly_hours"] - row["group_mean_hours"]) / row["group_mean_hours"] * 100
        abs_dev = abs(deviation)

        if abs_dev <= 5:
            return 100 - (abs_dev / 5) * 5
        elif abs_dev <= 10:
            return 95 - ((abs_dev - 5) / 5) * 15
        elif abs_dev <= 20:
            return 80 - ((abs_dev - 10) / 10) * 20
        else:
            return max(0, 60 - (abs_dev - 20) * 3)

    nurse_with_stats["fairness_score"] = nurse_with_stats.apply(calc_nurse_monthly_fairness, axis=1)

    # 按年月和组汇总公平感评分
    result = nurse_with_stats.groupby(["year_month", "group_name"]).agg(
        avg_fairness_score=("fairness_score", "mean"),
        nurse_count=("nurse_id", "count")
    ).reset_index()

    result["avg_fairness_score"] = result["avg_fairness_score"].round(1)
    result = result.sort_values(["year_month", "group_name"])
    return result[["year_month", "group_name", "avg_fairness_score", "nurse_count"]]


def compute_monthly_fairness_by_nurse(
    scheduling_records: List[SchedulingRecord],
    fairness_df: pd.DataFrame
) -> pd.DataFrame:
    """计算每月的个人公平感评分

    Args:
        scheduling_records: 排班记录列表
        fairness_df: 公平感评分DataFrame

    Returns:
        DataFrame，列: year_month, nurse_id, fairness_score
    """
    if not scheduling_records or fairness_df.empty:
        return pd.DataFrame(columns=["year_month", "nurse_id", "fairness_score"])

    # 获取每月每位护士的记录
    monthly_records = {}
    for rec in scheduling_records:
        year_month = rec.date.strftime("%Y-%m")
        key = (year_month, rec.nurse_id)
        if key not in monthly_records:
            monthly_records[key] = rec.department

    # 构建结果
    results = []
    for (year_month, nurse_id), department in monthly_records.items():
        # 获取该护士的公平感评分
        nurse_fairness = fairness_df[fairness_df["nurse_id"] == nurse_id]
        if not nurse_fairness.empty:
            score = nurse_fairness.iloc[0]["fairness_score"]
        else:
            score = 50.0  # 默认中等评分
        results.append({
            "year_month": year_month,
            "nurse_id": nurse_id,
            "fairness_score": score
        })

    return pd.DataFrame(results)


def detect_fairness_changepoint(
    trend_df: pd.DataFrame,
    group_name: Optional[str] = None
) -> List[Dict]:
    """使用变点检测识别公平感趋势的突变点

    采用滑动窗口均值差分方法检测突变点。

    Args:
        trend_df: 趋势DataFrame，包含 year_month, group_name, avg_fairness_score
        group_name: 可选，指定科室名称进行检测

    Returns:
        突变点列表，每项包含 year_month, score_before, score_after, change_magnitude
    """
    if trend_df.empty:
        return []

    # 筛选科室（如指定）
    if group_name:
        df = trend_df[trend_df["group_name"] == group_name].copy()
    else:
        df = trend_df.copy()

    if len(df) < 3:
        return []

    # 按时间排序
    df = df.sort_values("year_month")

    scores = df["avg_fairness_score"].values
    months = df["year_month"].tolist()

    # 使用一阶差分检测突变
    changepoints = []
    window_size = max(2, len(scores) // 4)

    for i in range(window_size, len(scores) - window_size):
        before_window = scores[max(0, i - window_size):i]
        after_window = scores[i:min(len(scores), i + window_size)]

        mean_before = np.mean(before_window)
        mean_after = np.mean(after_window)
        change = mean_after - mean_before

        # 检测显著变化（超过10分）
        if abs(change) >= 10:
            # 检查是否是局部最大变化
            prev_change = 0
            if i > window_size:
                prev_before = scores[max(0, i - window_size - 1):i - 1]
                prev_after = scores[i - 1:min(len(scores), i + window_size - 1)]
                prev_change = np.mean(prev_after) - np.mean(prev_before)

            # 如果当前变化比之前的变化更显著
            if abs(change) > abs(prev_change):
                changepoints.append({
                    "year_month": months[i],
                    "score_before": round(mean_before, 1),
                    "score_after": round(mean_after, 1),
                    "change_magnitude": round(change, 1),
                    "change_type": "improvement" if change > 0 else "decline"
                })

    # 去重：保留最显著的突变点
    if changepoints:
        changepoints.sort(key=lambda x: abs(x["change_magnitude"]), reverse=True)
        filtered = [changepoints[0]]
        for cp in changepoints[1:]:
            # 排除时间上过于接近的突变点
            months_diff = abs(
                int(filtered[-1]["year_month"].replace("-", "")) -
                int(cp["year_month"].replace("-", ""))
            )
            if months_diff >= 2:
                filtered.append(cp)
        return filtered

    return changepoints


def compute_trend_direction(
    trend_df: pd.DataFrame,
    group_name: Optional[str] = None
) -> Dict:
    """判断公平感趋势的改善或恶化方向

    Args:
        trend_df: 趋势DataFrame
        group_name: 可选，指定科室

    Returns:
        字典，包含 trend_direction (improving/declining/stable),
        slope, r_squared, recent_avg, earlier_avg
    """
    if trend_df.empty or len(trend_df) < 2:
        return {
            "trend_direction": "stable",
            "slope": 0,
            "r_squared": 0,
            "recent_avg": 0,
            "earlier_avg": 0
        }

    # 筛选科室
    if group_name:
        df = trend_df[trend_df["group_name"] == group_name].copy()
    else:
        # 全部数据取平均
        df = trend_df.groupby("year_month")["avg_fairness_score"].mean().reset_index()
        df["group_name"] = "overall"

    if len(df) < 2:
        return {
            "trend_direction": "stable",
            "slope": 0,
            "r_squared": 0,
            "recent_avg": 0,
            "earlier_avg": 0
        }

    df = df.sort_values("year_month")

    # 线性回归计算趋势
    x = np.arange(len(df))
    y = df["avg_fairness_score"].values

    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

    # 计算近期和早期平均值
    mid_point = len(df) // 2
    earlier_avg = float(np.mean(y[:mid_point])) if mid_point > 0 else float(y[0])
    recent_avg = float(np.mean(y[mid_point:])) if mid_point < len(y) else float(y[-1])

    # 判断趋势方向
    if abs(slope) < 0.5:
        trend_direction = "stable"
    elif slope > 0:
        trend_direction = "improving"
    else:
        trend_direction = "declining"

    return {
        "trend_direction": trend_direction,
        "slope": round(slope, 3),
        "r_squared": round(r_value ** 2, 3),
        "recent_avg": round(recent_avg, 1),
        "earlier_avg": round(earlier_avg, 1),
        "change": round(recent_avg - earlier_avg, 1)
    }


def get_top_decline_departments(
    scheduling_records: List[SchedulingRecord],
    fairness_df: pd.DataFrame,
    top_n: int = 3
) -> pd.DataFrame:
    """找出公平感恶化最快的科室

    Args:
        scheduling_records: 排班记录列表
        fairness_df: 公平感评分DataFrame
        top_n: 返回前N个恶化最严重的科室

    Returns:
        DataFrame，列: group_name, slope, r_squared, decline_score
    """
    if not scheduling_records or fairness_df.empty:
        return pd.DataFrame(columns=["group_name", "slope", "r_squared", "decline_score"])

    # 计算月度趋势
    monthly_trend = compute_monthly_fairness_trend(scheduling_records, fairness_df)

    if monthly_trend.empty:
        return pd.DataFrame(columns=["group_name", "slope", "r_squared", "decline_score"])

    # 计算每个科室的趋势
    results = []
    departments = monthly_trend["group_name"].unique()

    for dept in departments:
        trend_info = compute_trend_direction(monthly_trend, group_name=dept)
        if trend_info["trend_direction"] == "declining":
            results.append({
                "group_name": dept,
                "slope": trend_info["slope"],
                "r_squared": trend_info["r_squared"],
                "decline_score": round(abs(trend_info["slope"]) * 10, 1)
            })

    if not results:
        return pd.DataFrame(columns=["group_name", "slope", "r_squared", "decline_score"])

    result_df = pd.DataFrame(results)
    result_df = result_df.sort_values("decline_score", ascending=False)

    return result_df.head(top_n)


def compute_quarterly_fairness_trend(
    scheduling_records: List[SchedulingRecord],
    fairness_df: pd.DataFrame
) -> pd.DataFrame:
    """计算季度公平感趋势

    Args:
        scheduling_records: 排班记录列表
        fairness_df: 公平感评分DataFrame

    Returns:
        DataFrame，列: year_quarter, group_name, avg_fairness_score, nurse_count
    """
    if not scheduling_records or fairness_df.empty:
        return pd.DataFrame(columns=["year_quarter", "group_name", "avg_fairness_score", "nurse_count"])

    # 构建护士ID到科室的映射
    nurse_to_group: Dict[str, str] = {}
    for _, row in fairness_df.iterrows():
        nurse_to_group[row["nurse_id"]] = row["group_name"]

    # 按季度和护士汇总
    quarterly_data = []
    for rec in scheduling_records:
        quarter = (rec.date.month - 1) // 3 + 1
        year_quarter = f"{rec.date.year}-Q{quarter}"
        nurse_id = rec.nurse_id
        group_name = nurse_to_group.get(nurse_id)
        if group_name:
            quarterly_data.append({
                "year_quarter": year_quarter,
                "nurse_id": nurse_id,
                "group_name": group_name
            })

    if not quarterly_data:
        return pd.DataFrame(columns=["year_quarter", "group_name", "avg_fairness_score", "nurse_count"])

    quarterly_df = pd.DataFrame(quarterly_data)
    quarterly_groups = quarterly_df.groupby(["year_quarter", "group_name"])["nurse_id"].count().reset_index()
    quarterly_groups.columns = ["year_quarter", "group_name", "nurse_count"]

    # 合并公平感评分
    fairness_by_group = fairness_df.groupby("group_name")["fairness_score"].mean().reset_index()
    fairness_by_group.columns = ["group_name", "avg_fairness_score"]

    result = quarterly_groups.merge(fairness_by_group, on="group_name", how="left")
    result["avg_fairness_score"] = result["avg_fairness_score"].fillna(50.0)

    # 按季度排序
    result = result.sort_values(["year_quarter", "group_name"])
    return result[["year_quarter", "group_name", "avg_fairness_score", "nurse_count"]]