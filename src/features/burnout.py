"""
特征工程模块 - 倦怠风险预警模型

基于投诉率、离职率、工时异常等信号，构建倦怠风险评分，识别高风险护士和科室。
"""

from datetime import date
from typing import List, Dict, Tuple

import pandas as pd

from ..data_models import SchedulingRecord, ComplaintRecord, AttritionRecord
from .workload import get_total_hours_per_nurse, get_shift_type_counts_per_nurse


# 倦怠风险阈值配置
HIGH_COMPLAINT_RATE_THRESHOLD = 0.3  # 高投诉率阈值（次/月）
HIGH_ATTRITION_IMPACT = 20  # 有离职记录的护士额外风险加分
EXCESSIVE_WEEKLY_HOURS = 50  # 周均工时超50小时为过高
EXCESSIVE_NIGHT_SHIFTS = 4  # 月均夜班超4次为过高
EXCESSIVE_CONSECUTIVE_DAYS = 7  # 连续值班超7天为过高

# 倦怠风险评分权重
WEIGHT_COMPLAINT = 0.35  # 投诉率权重
WEIGHT_ATTRITION = 0.25  # 离职风险权重
WEIGHT_WORKLOAD = 0.25  # 工时异常权重
WEIGHT_NIGHT_SHIFT = 0.15  # 夜班过多权重


def compute_complaint_rate_per_nurse(
    complaint_records: List[ComplaintRecord],
    scheduling_records: List[SchedulingRecord]
) -> pd.DataFrame:
    """计算每位护士的投诉率

    投诉率 = 投诉次数 / 在职月份数

    Args:
        complaint_records: 投诉记录列表
        scheduling_records: 排班记录列表（用于计算在职月份）

    Returns:
        DataFrame，列: nurse_id, complaint_count, months_active, complaint_rate
    """
    if not complaint_records:
        # 无投诉记录，所有护士投诉率为0
        nurses = set(rec.nurse_id for rec in scheduling_records) if scheduling_records else set()
        if not nurses:
            return pd.DataFrame(columns=["nurse_id", "complaint_count", "months_active", "complaint_rate"])
        return pd.DataFrame({
            "nurse_id": list(nurses),
            "complaint_count": [0] * len(nurses),
            "months_active": [1] * len(nurses),  # 默认1个月
            "complaint_rate": [0.0] * len(nurses)
        })

    # 计算每位护士的投诉次数
    complaint_df = pd.DataFrame([
        {"nurse_id": rec.nurse_id, "complaint_date": rec.date}
        for rec in complaint_records
    ])
    complaint_counts = complaint_df.groupby("nurse_id").size().reset_index(name="complaint_count")

    # 计算每位护士的在职月份数（基于排班数据）
    if scheduling_records:
        months_df = pd.DataFrame([
            {"nurse_id": rec.nurse_id, "year_month": (rec.date.year, rec.date.month)}
            for rec in scheduling_records
        ])
        months_active = months_df.groupby("nurse_id")["year_month"].nunique().reset_index()
        months_active.columns = ["nurse_id", "months_active"]
    else:
        # 无排班数据时，使用投诉记录中的月份
        complaint_months = complaint_df.groupby("nurse_id")["complaint_date"].apply(
            lambda x: len(set(zip(x.dt.year, x.dt.month)))
        ).reset_index()
        complaint_months.columns = ["nurse_id", "months_active"]
        months_active = complaint_months

    # 合并投诉次数和月份
    result = pd.merge(complaint_counts, months_active, on="nurse_id", how="outer")
    result["complaint_count"] = result["complaint_count"].fillna(0).astype(int)
    result["months_active"] = result["months_active"].fillna(1).astype(int)
    result["complaint_rate"] = (result["complaint_count"] / result["months_active"]).round(3)

    # 确保所有护士都在结果中
    all_nurses = set(rec.nurse_id for rec in scheduling_records) if scheduling_records else set()
    all_nurses.update(rec.nurse_id for rec in complaint_records)
    missing_nurses = all_nurses - set(result["nurse_id"])
    if missing_nurses:
        missing_df = pd.DataFrame({
            "nurse_id": list(missing_nurses),
            "complaint_count": [0] * len(missing_nurses),
            "months_active": [1] * len(missing_nurses),
            "complaint_rate": [0.0] * len(missing_nurses)
        })
        result = pd.concat([result, missing_df], ignore_index=True)

    return result[["nurse_id", "complaint_count", "months_active", "complaint_rate"]]


def compute_attrition_risk_score(
    attrition_records: List[AttritionRecord],
    scheduling_records: List[SchedulingRecord]
) -> pd.DataFrame:
    """基于历史离职数据计算离职风险

    有离职记录的护士，离职风险评分较高。
    离职类型权重：辞职>调岗>退休

    Args:
        attrition_records: 离职记录列表
        scheduling_records: 排班记录列表

    Returns:
        DataFrame，列: nurse_id, has_attrition, attrition_type, attrition_risk_score
    """
    # 离职类型权重
    attrition_weights = {
        "辞职": 1.0,
        "调岗": 0.6,
        "退休": 0.3,
    }

    if not attrition_records:
        nurses = set(rec.nurse_id for rec in scheduling_records) if scheduling_records else set()
        if not nurses:
            return pd.DataFrame(columns=["nurse_id", "has_attrition", "attrition_type", "attrition_risk_score"])
        return pd.DataFrame({
            "nurse_id": list(nurses),
            "has_attrition": [False] * len(nurses),
            "attrition_type": ["无"] * len(nurses),
            "attrition_risk_score": [0.0] * len(nurses)
        })

    # 构建离职DataFrame
    attrition_df = pd.DataFrame([
        {
            "nurse_id": rec.nurse_id,
            "attrition_type": rec.attrition_type,
            "weight": attrition_weights.get(rec.attrition_type, 0.5)
        }
        for rec in attrition_records
    ])

    # 取每位护士最严重的离职类型
    attrition_max = attrition_df.loc[attrition_df.groupby("nurse_id")["weight"].idxmax()]
    attrition_max = attrition_max[["nurse_id", "attrition_type", "weight"]]
    attrition_max.columns = ["nurse_id", "attrition_type", "attrition_risk_score"]
    attrition_max["has_attrition"] = True

    # 确保所有护士都在结果中
    all_nurses = set(rec.nurse_id for rec in scheduling_records) if scheduling_records else set()
    all_nurses.update(rec.nurse_id for rec in attrition_records)
    missing_nurses = all_nurses - set(attrition_max["nurse_id"])
    if missing_nurses:
        missing_df = pd.DataFrame({
            "nurse_id": list(missing_nurses),
            "has_attrition": [False] * len(missing_nurses),
            "attrition_type": ["无"] * len(missing_nurses),
            "attrition_risk_score": [0.0] * len(missing_nurses)
        })
        attrition_max = pd.concat([attrition_max, missing_df], ignore_index=True)

    return attrition_max


def compute_workload_risk_score(scheduling_records: List[SchedulingRecord]) -> pd.DataFrame:
    """基于工时异常计算工作负荷风险

    考虑因素：
    - 周均工时过高（>50小时/周）
    - 月均夜班次数过多（>4次/月）
    - 最长连续值班天数过长（>7天）

    Args:
        scheduling_records: 排班记录列表

    Returns:
        DataFrame，列: nurse_id, weekly_avg_hours, night_shifts_per_month, max_consecutive_days, workload_risk_score
    """
    if not scheduling_records:
        return pd.DataFrame(columns=[
            "nurse_id", "weekly_avg_hours", "night_shifts_per_month",
            "max_consecutive_days", "workload_risk_score"
        ])

    # 计算周均工时
    total_hours = get_total_hours_per_nurse(scheduling_records)

    # 计算月均夜班次数
    shift_counts = get_shift_type_counts_per_nurse(scheduling_records)

    # 构建月份信息
    df = pd.DataFrame([
        {
            "nurse_id": rec.nurse_id,
            "date": rec.date,
            "year_month": (rec.date.year, rec.date.month),
            "shift_type": rec.shift_type,
            "is_work": rec.shift_type not in ("休息", "班休")
        }
        for rec in scheduling_records
    ])

    # 计算月均夜班
    night_df = df[df["shift_type"] == "夜班"].copy()
    if not night_df.empty:
        night_per_month = night_df.groupby("nurse_id").size().reset_index(name="night_count")
        months_per_nurse = df.groupby("nurse_id")["year_month"].nunique().reset_index()
        months_per_nurse.columns = ["nurse_id", "months_count"]
        night_per_month = pd.merge(night_per_month, months_per_nurse, on="nurse_id", how="outer")
        night_per_month["night_shifts_per_month"] = (night_per_month["night_count"] / night_per_month["months_count"]).round(2)
        night_per_month = night_per_month[["nurse_id", "night_shifts_per_month"]]
    else:
        nurses = set(rec.nurse_id for rec in scheduling_records)
        night_per_month = pd.DataFrame({
            "nurse_id": list(nurses),
            "night_shifts_per_month": [0.0] * len(nurses)
        })

    # 计算连续值班天数
    from .workload import get_consecutive_workdays_per_nurse
    consecutive = get_consecutive_workdays_per_nurse(scheduling_records)
    consecutive = consecutive[["nurse_id", "max_consecutive_days"]]

    # 合并所有数据
    result = pd.merge(total_hours, shift_counts[["nurse_id", "夜班"]], on="nurse_id", how="outer")
    result = pd.merge(result, night_per_month, on="nurse_id", how="outer")
    result = pd.merge(result, consecutive, on="nurse_id", how="outer")

    # 计算周均工时（假设每月4周）
    result["weekly_avg_hours"] = (result["total_hours"] / 4).round(2)  # 简化：固定4周

    # 计算工作负荷风险评分（0-100）
    def calc_workload_score(row):
        score = 0.0

        # 周均工时风险
        if row["weekly_avg_hours"] > 60:
            score += 40
        elif row["weekly_avg_hours"] > 50:
            score += 30
        elif row["weekly_avg_hours"] > 45:
            score += 15

        # 夜班过多风险
        if row["night_shifts_per_month"] > 6:
            score += 35
        elif row["night_shifts_per_month"] > 4:
            score += 25
        elif row["night_shifts_per_month"] > 3:
            score += 10

        # 连续值班过长风险
        if row["max_consecutive_days"] > 10:
            score += 25
        elif row["max_consecutive_days"] > 7:
            score += 15
        elif row["max_consecutive_days"] > 5:
            score += 5

        return min(100, score)

    result["workload_risk_score"] = result.apply(calc_workload_score, axis=1).round(2)
    result["夜班"] = result["夜班"].fillna(0).astype(int)
    result["weekly_avg_hours"] = result["weekly_avg_hours"].fillna(0)
    result["night_shifts_per_month"] = result["night_shifts_per_month"].fillna(0)
    result["max_consecutive_days"] = result["max_consecutive_days"].fillna(0).astype(int)

    return result[["nurse_id", "weekly_avg_hours", "night_shifts_per_month", "max_consecutive_days", "workload_risk_score"]]


def compute_burnout_risk_score(
    scheduling_records: List[SchedulingRecord],
    complaint_records: List[ComplaintRecord],
    attrition_records: List[AttritionRecord]
) -> pd.DataFrame:
    """综合工时、投诉、离职计算倦怠风险（0-100）

    倦怠风险评分综合考虑：
    - 投诉率（权重35%）
    - 离职风险（权重25%）
    - 工时异常（权重25%）
    - 夜班过多（权重15%）

    Args:
        scheduling_records: 排班记录列表
        complaint_records: 投诉记录列表
        attrition_records: 离职记录列表

    Returns:
        DataFrame，列: nurse_id, burnout_risk_score, risk_level, risk_factors
    """
    if not scheduling_records and not complaint_records and not attrition_records:
        return pd.DataFrame(columns=["nurse_id", "burnout_risk_score", "risk_level", "risk_factors"])

    # 计算各维度风险
    complaint_rate = compute_complaint_rate_per_nurse(complaint_records, scheduling_records)
    attrition_risk = compute_attrition_risk_score(attrition_records, scheduling_records)
    workload_risk = compute_workload_risk_score(scheduling_records)

    # 合并所有数据
    result = pd.merge(complaint_rate, attrition_risk, on="nurse_id", how="outer")
    result = pd.merge(result, workload_risk, on="nurse_id", how="outer")

    # 填充缺失值
    result["complaint_count"] = result["complaint_count"].fillna(0).astype(int)
    result["months_active"] = result["months_active"].fillna(1).astype(int)
    result["complaint_rate"] = result["complaint_rate"].fillna(0.0)
    result["has_attrition"] = result["has_attrition"].fillna(False)
    result["attrition_type"] = result["attrition_type"].fillna("无")
    result["attrition_risk_score"] = result["attrition_risk_score"].fillna(0.0)
    result["weekly_avg_hours"] = result["weekly_avg_hours"].fillna(0.0)
    result["night_shifts_per_month"] = result["night_shifts_per_month"].fillna(0.0)
    result["max_consecutive_days"] = result["max_consecutive_days"].fillna(0).astype(int)
    result["workload_risk_score"] = result["workload_risk_score"].fillna(0.0)

    # 归一化投诉率为0-100评分
    def normalize_complaint_rate(rate):
        if rate == 0:
            return 0
        elif rate < 0.1:
            return rate * 100  # 0-10
        elif rate < 0.3:
            return 10 + (rate - 0.1) * 150  # 10-40
        elif rate < 0.5:
            return 40 + (rate - 0.3) * 200  # 40-80
        else:
            return min(100, 80 + (rate - 0.5) * 40)  # 80-100

    result["complaint_score"] = result["complaint_rate"].apply(normalize_complaint_rate)

    # 计算综合倦怠风险评分
    result["burnout_risk_score"] = (
        result["complaint_score"] * WEIGHT_COMPLAINT +
        result["attrition_risk_score"] * WEIGHT_ATTRITION * 100 +
        result["workload_risk_score"] * WEIGHT_WORKLOAD +
        (result["night_shifts_per_month"] / 8 * 100) * WEIGHT_NIGHT_SHIFT  # 归一化夜班评分
    ).round(2)

    # 确保评分在0-100范围内
    result["burnout_risk_score"] = result["burnout_risk_score"].clip(0, 100)

    # 风险等级
    def get_risk_level(score):
        if score < 30:
            return "低风险"
        elif score < 50:
            return "中风险"
        elif score < 70:
            return "高风险"
        else:
            return "极高风险"

    result["risk_level"] = result["burnout_risk_score"].apply(get_risk_level)

    # 风险因素列表
    def get_risk_factors(row):
        factors = []
        if row["complaint_rate"] > 0.2:
            factors.append(f"投诉率高({row['complaint_rate']:.2f}次/月)")
        if row["has_attrition"]:
            factors.append(f"有离职记录({row['attrition_type']})")
        if row["weekly_avg_hours"] > 50:
            factors.append(f"周均工时过高({row['weekly_avg_hours']:.1f}h)")
        if row["night_shifts_per_month"] > 4:
            factors.append(f"夜班过多({row['night_shifts_per_month']:.1f}次/月)")
        if row["max_consecutive_days"] > 7:
            factors.append(f"连续值班过长({row['max_consecutive_days']}天)")
        return "; ".join(factors) if factors else "无明显风险因素"

    result["risk_factors"] = result.apply(get_risk_factors, axis=1)

    return result[["nurse_id", "burnout_risk_score", "risk_level", "risk_factors",
                   "complaint_rate", "attrition_type", "weekly_avg_hours",
                   "night_shifts_per_month", "max_consecutive_days"]]


def get_high_risk_nurses(
    burnout_df: pd.DataFrame,
    threshold: float = 70.0
) -> pd.DataFrame:
    """识别高风险护士名单

    Args:
        burnout_df: 倦怠风险评分DataFrame（由compute_burnout_risk_score返回）
        threshold: 高风险阈值，默认70.0

    Returns:
        高风险护士DataFrame，按风险评分降序排列
    """
    if burnout_df.empty:
        return pd.DataFrame(columns=burnout_df.columns.tolist() + ["rank"])

    high_risk = burnout_df[burnout_df["burnout_risk_score"] >= threshold].copy()
    high_risk = high_risk.sort_values("burnout_risk_score", ascending=False)
    high_risk["rank"] = range(1, len(high_risk) + 1)

    return high_risk


def get_high_risk_departments(
    scheduling_records: List[SchedulingRecord],
    burnout_df: pd.DataFrame
) -> pd.DataFrame:
    """识别高风险科室

    科室风险 = 该科室高风险护士比例 × 该科室平均倦怠风险

    Args:
        scheduling_records: 排班记录列表
        burnout_df: 倦怠风险评分DataFrame

    Returns:
        高风险科室DataFrame，按风险评分降序排列
    """
    if burnout_df.empty or not scheduling_records:
        return pd.DataFrame(columns=["department", "nurse_count", "high_risk_count",
                                     "high_risk_ratio", "avg_burnout_score", "risk_level"])

    # 获取每位护士的科室信息
    nurse_dept = pd.DataFrame([
        {"nurse_id": rec.nurse_id, "department": rec.department}
        for rec in scheduling_records
    ]).drop_duplicates()

    # 合并科室信息
    burnout_with_dept = pd.merge(burnout_df, nurse_dept, on="nurse_id", how="left")

    # 按科室汇总
    dept_stats = []
    for dept, group in burnout_with_dept.groupby("department"):
        total_nurses = len(group)
        high_risk_count = len(group[group["burnout_risk_score"] >= 70])
        high_risk_ratio = high_risk_count / total_nurses if total_nurses > 0 else 0
        avg_burnout = group["burnout_risk_score"].mean()

        # 科室风险评分 = 高风险比例*50 + 平均倦怠*50
        dept_risk = high_risk_ratio * 50 + (avg_burnout / 100) * 50

        dept_stats.append({
            "department": dept,
            "nurse_count": total_nurses,
            "high_risk_count": high_risk_count,
            "high_risk_ratio": round(high_risk_ratio, 3),
            "avg_burnout_score": round(avg_burnout, 2),
            "risk_level": "高风险" if dept_risk >= 50 else ("中风险" if dept_risk >= 30 else "低风险")
        })

    result = pd.DataFrame(dept_stats)
    result = result.sort_values("avg_burnout_score", ascending=False)

    return result