"""
特征工程模块 - 组内公平性计算

计算组内公平性指标：同组（科室）内个人工时与组均值的差异、标准差、偏离比例。

注意：由于 SchedulingRecord 未包含工龄/职称字段，按科室分组。
同一科室的护士具有相似的背景和职责级别，适合进行组内公平性比较。
"""

from typing import Dict, List, Optional, Tuple

import pandas as pd
import numpy as np

from ..data_models import SchedulingRecord


def group_nurses_by_department(scheduling_records: List[SchedulingRecord]) -> Dict[str, List[str]]:
    """按科室对护士进行分组

    Args:
        scheduling_records: 排班记录列表

    Returns:
        字典，key=科室名称, value=该科室的护士ID列表
    """
    if not scheduling_records:
        return {}

    # 收集每个护士所属的科室（假设同一护士只属于一个科室）
    nurse_to_dept: Dict[str, str] = {}
    for rec in scheduling_records:
        if rec.nurse_id not in nurse_to_dept:
            nurse_to_dept[rec.nurse_id] = rec.department

    # 按科室分组
    dept_to_nurses: Dict[str, List[str]] = {}
    for nurse_id, dept in nurse_to_dept.items():
        if dept not in dept_to_nurses:
            dept_to_nurses[dept] = []
        dept_to_nurses[dept].append(nurse_id)

    return dept_to_nurses


def compute_group_mean_hours(
    scheduling_records: List[SchedulingRecord],
    group_mapping: Dict[str, List[str]]
) -> pd.DataFrame:
    """计算每个分组的平均工时

    Args:
        scheduling_records: 排班记录列表
        group_mapping: 科室到护士ID列表的映射

    Returns:
        DataFrame，列: group_name, mean_hours, nurse_count
    """
    if not scheduling_records:
        return pd.DataFrame(columns=["group_name", "mean_hours", "nurse_count"])

    # 计算每位护士的总工时
    from .workload import get_shift_hours

    nurse_hours: Dict[str, float] = {}
    for rec in scheduling_records:
        if rec.nurse_id not in nurse_hours:
            nurse_hours[rec.nurse_id] = 0
        nurse_hours[rec.nurse_id] += get_shift_hours(rec.shift_type)

    # 计算每个分组的平均工时
    results = []
    for group_name, nurse_ids in group_mapping.items():
        group_hours = [nurse_hours[n] for n in nurse_ids if n in nurse_hours]
        if group_hours:
            results.append({
                "group_name": group_name,
                "mean_hours": np.mean(group_hours),
                "nurse_count": len(group_hours),
                "std_hours": np.std(group_hours) if len(group_hours) > 1 else 0
            })

    return pd.DataFrame(results)


def compute_deviation_from_group_mean(
    scheduling_records: List[SchedulingRecord],
    group_mapping: Dict[str, List[str]]
) -> pd.DataFrame:
    """计算每位护士相对于组均值的偏离

    Args:
        scheduling_records: 排班记录列表
        group_mapping: 科室到护士ID列表的映射

    Returns:
        DataFrame，列: nurse_id, group_name, personal_hours, group_mean_hours, deviation_hours, deviation_ratio
    """
    if not scheduling_records:
        return pd.DataFrame(columns=[
            "nurse_id", "group_name", "personal_hours", "group_mean_hours", "deviation_hours", "deviation_ratio"
        ])

    # 计算每位护士的总工时
    from .workload import get_shift_hours

    nurse_hours: Dict[str, float] = {}
    for rec in scheduling_records:
        if rec.nurse_id not in nurse_hours:
            nurse_hours[rec.nurse_id] = 0
        nurse_hours[rec.nurse_id] += get_shift_hours(rec.shift_type)

    # 构建护士到科室的映射
    nurse_to_group: Dict[str, str] = {}
    for group_name, nurse_ids in group_mapping.items():
        for nurse_id in nurse_ids:
            nurse_to_group[nurse_id] = group_name

    # 计算每个分组的平均工时
    group_mean_hours: Dict[str, float] = {}
    for group_name, nurse_ids in group_mapping.items():
        group_hours = [nurse_hours[n] for n in nurse_ids if n in nurse_hours]
        if group_hours:
            group_mean_hours[group_name] = np.mean(group_hours)

    # 计算每位护士的偏离
    results = []
    for nurse_id, hours in nurse_hours.items():
        group_name = nurse_to_group.get(nurse_id)
        if group_name and group_name in group_mean_hours:
            mean_hours = group_mean_hours[group_name]
            deviation_hours = hours - mean_hours
            # 偏离比例：相对于均值的百分比
            deviation_ratio = (deviation_hours / mean_hours * 100) if mean_hours != 0 else 0

            results.append({
                "nurse_id": nurse_id,
                "group_name": group_name,
                "personal_hours": round(hours, 2),
                "group_mean_hours": round(mean_hours, 2),
                "deviation_hours": round(deviation_hours, 2),
                "deviation_ratio": round(deviation_ratio, 2)
            })

    return pd.DataFrame(results)


def compute_fairness_score(
    deviation_df: pd.DataFrame,
    max_deviation_threshold: float = 20.0
) -> pd.DataFrame:
    """基于偏离度计算公平感分（0-100）

    公平感评分逻辑：
    - 偏离度越小，分数越高
    - 偏离度为0时，分数为100（完全公平）
    - 偏离度达到阈值时，分数为0（完全不公平）

    采用分段线性映射：
    - deviation_ratio 绝对值 <= 5%: 分数 95-100
    - deviation_ratio 绝对值 5%-10%: 分数 80-95
    - deviation_ratio 绝对值 10%-20%: 分数 60-80
    - deviation_ratio 绝对值 > 20%: 分数 0-60（急剧下降）

    Args:
        deviation_df: 偏离度DataFrame
        max_deviation_threshold: 最大偏离阈值（默认20%），超过此值分数接近0

    Returns:
        DataFrame，在输入DataFrame基础上增加 fairness_score 列
    """
    if deviation_df.empty:
        return deviation_df

    df = deviation_df.copy()

    def calc_score(deviation_ratio: float) -> float:
        """计算公平感分数"""
        abs_ratio = abs(deviation_ratio)

        if abs_ratio <= 5:
            # 5%以内：95-100分
            return 100 - (abs_ratio / 5) * 5
        elif abs_ratio <= 10:
            # 5%-10%：80-95分
            return 95 - ((abs_ratio - 5) / 5) * 15
        elif abs_ratio <= 20:
            # 10%-20%：60-80分
            return 80 - ((abs_ratio - 10) / 10) * 20
        else:
            # 超过20%：急剧下降
            return max(0, 60 - (abs_ratio - 20) * 3)

    df["fairness_score"] = df["deviation_ratio"].apply(calc_score).round(1)
    return df


def get_group_fairness_summary(
    fairness_df: pd.DataFrame,
    group_mapping: Dict[str, List[str]]
) -> pd.DataFrame:
    """获取分组公平性汇总

    Args:
        fairness_df: 公平感评分DataFrame
        group_mapping: 科室到护士ID列表的映射

    Returns:
        DataFrame，列: group_name, avg_fairness_score, fairness_std, high_risk_count, total_nurses
    """
    if fairness_df.empty:
        return pd.DataFrame(columns=[
            "group_name", "avg_fairness_score", "fairness_std", "high_risk_count", "total_nurses"
        ])

    results = []
    for group_name, nurse_ids in group_mapping.items():
        group_data = fairness_df[fairness_df["nurse_id"].isin(nurse_ids)]
        if not group_data.empty:
            scores = group_data["fairness_score"]
            high_risk = (scores < 60).sum()

            results.append({
                "group_name": group_name,
                "avg_fairness_score": round(scores.mean(), 1),
                "fairness_std": round(scores.std(), 1) if len(scores) > 1 else 0,
                "high_risk_count": int(high_risk),
                "total_nurses": len(scores)
            })

    return pd.DataFrame(results)


def get_unfairness_nurses(
    fairness_df: pd.DataFrame,
    threshold: float = 60.0
) -> pd.DataFrame:
    """获取公平感过低的护士列表

    Args:
        fairness_df: 公平感评分DataFrame
        threshold: 公平感分数阈值（默认60分）

    Returns:
        DataFrame，低于阈值的护士及其公平感评分和偏离详情
    """
    if fairness_df.empty:
        return pd.DataFrame(columns=[
            "nurse_id", "group_name", "fairness_score", "personal_hours", "group_mean_hours", "deviation_hours", "deviation_ratio"
        ])

    return fairness_df[fairness_df["fairness_score"] < threshold].sort_values(
        "fairness_score"
    )[["nurse_id", "group_name", "fairness_score", "personal_hours", "group_mean_hours", "deviation_hours", "deviation_ratio"]]


def compute_intra_group_inequality(
    scheduling_records: List[SchedulingRecord]
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """计算组内不公平性的综合入口函数

    整合分组、偏离度计算和公平感评分，返回详细数据和汇总数据。

    Args:
        scheduling_records: 排班记录列表

    Returns:
        Tuple[fairness_detail_df, group_summary_df]
        - fairness_detail_df: 每位护士的公平感评分详情
        - group_summary_df: 每个分组的公平性汇总
    """
    if not scheduling_records:
        return (
            pd.DataFrame(columns=[
                "nurse_id", "group_name", "personal_hours", "group_mean_hours",
                "deviation_hours", "deviation_ratio", "fairness_score"
            ]),
            pd.DataFrame(columns=[
                "group_name", "avg_fairness_score", "fairness_std", "high_risk_count", "total_nurses"
            ])
        )

    # 按科室分组
    group_mapping = group_nurses_by_department(scheduling_records)

    # 计算组内偏离
    deviation_df = compute_deviation_from_group_mean(scheduling_records, group_mapping)

    # 计算公平感评分
    fairness_df = compute_fairness_score(deviation_df)

    # 计算分组汇总
    group_summary = get_group_fairness_summary(fairness_df, group_mapping)

    return fairness_df, group_summary
