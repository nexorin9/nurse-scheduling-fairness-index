"""
特征工程模块 - 个人工时统计

从排班数据中提取个人工时统计特征：总工时、白班/夜班次数、节假日值班次数、连续值班天数、平均每周工时。
"""

from datetime import date
from typing import List

import pandas as pd

from ..data_models import SchedulingRecord

# 班次工时定义（小时）
SHIFT_HOURS = {
    "白班": 8,
    "夜班": 12,
    "中班": 8,
    "休息": 0,
    "班休": 0,
}

# 周末weekday: 5=周六, 6=周日
WEEKEND_WEEKDAYS = {5, 6}

# 节假日月份/日期（简化处理：元旦、春节、劳动节、国庆节）
HOLIDAY_DATES = {
    (1, 1),   # 元旦
    (5, 1),   # 劳动节
    (10, 1),  # 国庆节
}


def get_shift_hours(shift_type: str) -> int:
    """获取班次对应的工时"""
    return SHIFT_HOURS.get(shift_type, 0)


def is_weekend(weekday: int) -> bool:
    """判断是否为周末"""
    return weekday in WEEKEND_WEEKDAYS


def is_holiday(record_date: date) -> bool:
    """判断是否为节假日（简化判断：固定日期）"""
    return (record_date.month, record_date.day) in HOLIDAY_DATES


def get_total_hours_per_nurse(scheduling_records: List[SchedulingRecord]) -> pd.DataFrame:
    """计算每位护士的总工时

    Args:
        scheduling_records: 排班记录列表

    Returns:
        DataFrame，列: nurse_id, total_hours
    """
    if not scheduling_records:
        return pd.DataFrame(columns=["nurse_id", "total_hours"])

    df = pd.DataFrame([
        {
            "nurse_id": rec.nurse_id,
            "hours": get_shift_hours(rec.shift_type)
        }
        for rec in scheduling_records
    ])

    result = df.groupby("nurse_id")["hours"].sum().reset_index()
    result.columns = ["nurse_id", "total_hours"]
    return result


def get_shift_type_counts_per_nurse(scheduling_records: List[SchedulingRecord]) -> pd.DataFrame:
    """计算每位护士各班次的次数

    Args:
        scheduling_records: 排班记录列表

    Returns:
        DataFrame，列: nurse_id, 白班, 夜班, 中班, 休息, 班休
    """
    if not scheduling_records:
        return pd.DataFrame(columns=["nurse_id", "白班", "夜班", "中班", "休息", "班休"])

    df = pd.DataFrame([
        {
            "nurse_id": rec.nurse_id,
            "shift_type": rec.shift_type
        }
        for rec in scheduling_records
    ])

    # 交叉表统计各班次数量
    pivot = pd.crosstab(df["nurse_id"], df["shift_type"])

    # 确保所有班次类型都存在
    for shift_type in SHIFT_HOURS.keys():
        if shift_type not in pivot.columns:
            pivot[shift_type] = 0

    pivot = pivot.reset_index()
    pivot.columns.name = None

    # 保持固定列顺序
    columns = ["nurse_id", "白班", "夜班", "中班", "休息", "班休"]
    for col in columns[1:]:
        if col not in pivot.columns:
            pivot[col] = 0

    return pivot[["nurse_id", "白班", "夜班", "中班", "休息", "班休"]]


def get_holiday_shifts_per_nurse(scheduling_records: List[SchedulingRecord]) -> pd.DataFrame:
    """计算每位护士节假日值班次数

    Args:
        scheduling_records: 排班记录列表

    Returns:
        DataFrame，列: nurse_id, holiday_shifts, weekend_shifts
    """
    if not scheduling_records:
        return pd.DataFrame(columns=["nurse_id", "holiday_shifts", "weekend_shifts"])

    records_with_flags = []
    for rec in scheduling_records:
        is_holiday_shift = 1 if is_holiday(rec.date) else 0
        is_weekend_shift = 1 if is_weekend(rec.weekday) else 0
        # 节假日值班优先计算
        if is_holiday_shift:
            records_with_flags.append({
                "nurse_id": rec.nurse_id,
                "holiday_count": 1,
                "weekend_count": 0
            })
        elif is_weekend_shift:
            records_with_flags.append({
                "nurse_id": rec.nurse_id,
                "holiday_count": 0,
                "weekend_count": 1
            })

    if not records_with_flags:
        # 没有节假日或周末值班
        nurses = set(rec.nurse_id for rec in scheduling_records)
        return pd.DataFrame({
            "nurse_id": list(nurses),
            "holiday_shifts": [0] * len(nurses),
            "weekend_shifts": [0] * len(nurses)
        })

    df = pd.DataFrame(records_with_flags)
    result = df.groupby("nurse_id").sum().reset_index()
    result.columns = ["nurse_id", "holiday_shifts", "weekend_shifts"]

    # 确保所有护士都在结果中
    all_nurses = set(rec.nurse_id for rec in scheduling_records)
    result_nurses = set(result["nurse_id"])
    missing_nurses = all_nurses - result_nurses

    if missing_nurses:
        missing_df = pd.DataFrame({
            "nurse_id": list(missing_nurses),
            "holiday_shifts": [0] * len(missing_nurses),
            "weekend_shifts": [0] * len(missing_nurses)
        })
        result = pd.concat([result, missing_df], ignore_index=True)

    return result


def get_consecutive_workdays_per_nurse(scheduling_records: List[SchedulingRecord]) -> pd.DataFrame:
    """计算每位护士的最长连续值班天数

    Args:
        scheduling_records: 排班记录列表

    Returns:
        DataFrame，列: nurse_id, max_consecutive_days, total_work_days
    """
    if not scheduling_records:
        return pd.DataFrame(columns=["nurse_id", "max_consecutive_days", "total_work_days"])

    # 按护士和日期分组（同一护士同一天可能有多条记录，取主班次）
    df = pd.DataFrame([
        {
            "nurse_id": rec.nurse_id,
            "date": rec.date,
            "is_work": rec.shift_type not in ("休息", "班休")
        }
        for rec in scheduling_records
    ])

    # 去重：同一护士同一天只算一次
    df = df.drop_duplicates(subset=["nurse_id", "date"])

    # 按护士分组计算
    results = []
    for nurse_id, group in df.groupby("nurse_id"):
        group = group.sort_values("date")
        work_dates = group[group["is_work"]]["date"].tolist()

        if not work_dates:
            results.append({
                "nurse_id": nurse_id,
                "max_consecutive_days": 0,
                "total_work_days": 0
            })
            continue

        total_work_days = len(work_dates)

        # 计算最长连续天数
        max_consecutive = 1
        current_consecutive = 1
        for i in range(1, len(work_dates)):
            delta = (work_dates[i] - work_dates[i-1]).days
            if delta == 1:
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            elif delta > 1:
                current_consecutive = 1

        results.append({
            "nurse_id": nurse_id,
            "max_consecutive_days": max_consecutive,
            "total_work_days": total_work_days
        })

    return pd.DataFrame(results)


def get_weekly_hours_distribution(scheduling_records: List[SchedulingRecord]) -> pd.DataFrame:
    """计算每位护士的周均工时和工时分布统计

    Args:
        scheduling_records: 排班记录列表

    Returns:
        DataFrame，列: nurse_id, weekly_avg_hours, weekly_std_hours, min_weekly_hours, max_weekly_hours
    """
    if not scheduling_records:
        return pd.DataFrame(columns=[
            "nurse_id", "weekly_avg_hours", "weekly_std_hours", "min_weekly_hours", "max_weekly_hours"
        ])

    # 构建DataFrame
    df = pd.DataFrame([
        {
            "nurse_id": rec.nurse_id,
            "date": rec.date,
            "year_week": (rec.date.year, rec.date.isocalendar()[1]),
            "hours": get_shift_hours(rec.shift_type)
        }
        for rec in scheduling_records
    ])

    # 按护士和周分组计算周工时
    weekly = df.groupby(["nurse_id", "year_week"])["hours"].sum().reset_index()
    weekly.columns = ["nurse_id", "year_week", "weekly_hours"]

    # 按护士汇总统计
    results = []
    for nurse_id, group in weekly.groupby("nurse_id"):
        hours = group["weekly_hours"]
        results.append({
            "nurse_id": nurse_id,
            "weekly_avg_hours": round(hours.mean(), 2),
            "weekly_std_hours": round(hours.std() if len(hours) > 1 else 0, 2),
            "min_weekly_hours": hours.min(),
            "max_weekly_hours": hours.max()
        })

    return pd.DataFrame(results)