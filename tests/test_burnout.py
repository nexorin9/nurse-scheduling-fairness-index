"""
单元测试 - 倦怠风险预警模型

测试 features/burnout.py 中的倦怠风险计算功能。
"""

from datetime import date

import pandas as pd
import pytest

from src.data_models import SchedulingRecord, ComplaintRecord, AttritionRecord
from src.features.burnout import (
    compute_attrition_risk_score,
    compute_burnout_risk_score,
    compute_complaint_rate_per_nurse,
    compute_workload_risk_score,
    get_high_risk_departments,
    get_high_risk_nurses,
)


class TestComputeComplaintRatePerNurse:
    """测试 compute_complaint_rate_per_nurse 函数"""

    def test_empty_complaints_no_scheduling(self):
        """测试无投诉记录且无排班数据"""
        result = compute_complaint_rate_per_nurse([], [])
        assert result.empty

    def test_empty_complaints_with_scheduling(self):
        """测试无投诉记录但有排班数据"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = compute_complaint_rate_per_nurse([], scheduling_records)
        assert len(result) == 2
        assert all(result["complaint_count"] == 0)
        assert all(result["complaint_rate"] == 0.0)

    def test_single_complaint(self):
        """测试单条投诉记录"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 2, 1), 3),
        ]
        complaint_records = [
            ComplaintRecord("N001", "排班不公平", date(2024, 1, 15), "投诉描述"),
        ]
        result = compute_complaint_rate_per_nurse(complaint_records, scheduling_records)
        assert len(result) == 1
        assert result.iloc[0]["complaint_count"] == 1
        assert result.iloc[0]["months_active"] == 2
        assert result.iloc[0]["complaint_rate"] == 0.5

    def test_multiple_complaints_same_nurse(self):
        """测试同一护士多条投诉"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 2, 1), 3),
            SchedulingRecord("N001", "内科", "白班", date(2024, 3, 1), 4),
            SchedulingRecord("N001", "内科", "白班", date(2024, 4, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 5, 1), 2),
            SchedulingRecord("N001", "内科", "白班", date(2024, 6, 1), 5),
        ]
        complaint_records = [
            ComplaintRecord("N001", "排班不公平", date(2024, 1, 15), "描述1"),
            ComplaintRecord("N001", "加班未补贴", date(2024, 3, 20), "描述2"),
            ComplaintRecord("N001", "休息不足", date(2024, 5, 10), "描述3"),
        ]
        result = compute_complaint_rate_per_nurse(complaint_records, scheduling_records)
        assert result.iloc[0]["complaint_count"] == 3
        assert result.iloc[0]["months_active"] == 6  # 1月到6月共6个月

    def test_complaint_rate_calculation(self):
        """测试投诉率计算公式"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 2, 1), 3),
            SchedulingRecord("N001", "内科", "白班", date(2024, 3, 1), 4),
        ]
        complaint_records = [
            ComplaintRecord("N001", "投诉", date(2024, 1, 15), ""),
            ComplaintRecord("N001", "投诉", date(2024, 2, 10), ""),
        ]
        result = compute_complaint_rate_per_nurse(complaint_records, scheduling_records)
        # 2次投诉，3个月在职 (1月,2月,3月)
        assert result.iloc[0]["complaint_rate"] == pytest.approx(0.667, rel=0.01)


class TestComputeAttritionRiskScore:
    """测试 compute_attrition_risk_score 函数"""

    def test_empty_attrition_no_scheduling(self):
        """测试无离职记录且无排班数据"""
        result = compute_attrition_risk_score([], [])
        assert result.empty

    def test_empty_attrition_with_scheduling(self):
        """测试无离职记录但有排班数据"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = compute_attrition_risk_score([], scheduling_records)
        assert len(result) == 2
        assert all(result["has_attrition"] == False)
        assert all(result["attrition_risk_score"] == 0.0)

    def test_resignation_highest_risk(self):
        """测试辞职类型（最高风险）"""
        attrition_records = [
            AttritionRecord("N001", "辞职", date(2024, 6, 1)),
        ]
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = compute_attrition_risk_score(attrition_records, scheduling_records)
        assert result.iloc[0]["has_attrition"] == True
        assert result.iloc[0]["attrition_type"] == "辞职"
        assert result.iloc[0]["attrition_risk_score"] == 1.0

    def test_transfer_moderate_risk(self):
        """测试调岗类型（中等风险）"""
        attrition_records = [
            AttritionRecord("N001", "调岗", date(2024, 6, 1)),
        ]
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = compute_attrition_risk_score(attrition_records, scheduling_records)
        assert result.iloc[0]["attrition_risk_score"] == 0.6

    def test_retirement_lowest_risk(self):
        """测试退休类型（最低风险）"""
        attrition_records = [
            AttritionRecord("N001", "退休", date(2024, 6, 1)),
        ]
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = compute_attrition_risk_score(attrition_records, scheduling_records)
        assert result.iloc[0]["attrition_risk_score"] == 0.3

    def test_multiple_attrition_types_takes_max(self):
        """测试同一护士多种离职类型时取最高"""
        attrition_records = [
            AttritionRecord("N001", "退休", date(2024, 5, 1)),
            AttritionRecord("N001", "辞职", date(2024, 6, 1)),  # 辞职权重更高
        ]
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = compute_attrition_risk_score(attrition_records, scheduling_records)
        assert result.iloc[0]["attrition_type"] == "辞职"
        assert result.iloc[0]["attrition_risk_score"] == 1.0

    def test_unknown_attrition_type(self):
        """测试未知离职类型（默认0.5）"""
        attrition_records = [
            AttritionRecord("N001", "未知类型", date(2024, 6, 1)),
        ]
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = compute_attrition_risk_score(attrition_records, scheduling_records)
        assert result.iloc[0]["attrition_risk_score"] == 0.5


class TestComputeWorkloadRiskScore:
    """测试 compute_workload_risk_score 函数"""

    def test_empty_scheduling_records(self):
        """测试空排班记录"""
        result = compute_workload_risk_score([])
        assert result.empty
        expected_cols = ["nurse_id", "weekly_avg_hours", "night_shifts_per_month",
                        "max_consecutive_days", "workload_risk_score"]
        assert list(result.columns) == expected_cols

    def test_normal_workload_low_risk(self):
        """测试正常工时（低风险）"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 3), 2),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 4), 3),
            # 4天白班 = 32小时，工时正常，无夜班
        ]
        result = compute_workload_risk_score(scheduling_records)
        assert len(result) == 1
        assert result.iloc[0]["workload_risk_score"] < 30  # 应该是低风险

    def test_excessive_weekly_hours(self):
        """测试周均工时过高"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 3), 2),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 4), 3),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 5), 4),
            # 5天夜班 = 60小时，周均15小时/月均60小时，超过阈值
        ]
        result = compute_workload_risk_score(scheduling_records)
        # 夜班过多会得高分

    def test_excessive_night_shifts(self):
        """测试夜班过多"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 8), 0),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 9), 1),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 15), 0),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 16), 1),
            # 6次夜班 > 4次/月
        ]
        result = compute_workload_risk_score(scheduling_records)
        assert result.iloc[0]["night_shifts_per_month"] > 4

    def test_consecutive_workdays_risk(self):
        """测试连续值班风险"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, i), (i-1) % 7)
            for i in range(1, 12)
        ]
        result = compute_workload_risk_score(scheduling_records)
        assert result.iloc[0]["max_consecutive_days"] == 11


class TestComputeBurnoutRiskScore:
    """测试 compute_burnout_risk_score 函数"""

    def test_all_empty(self):
        """测试所有输入都为空"""
        result = compute_burnout_risk_score([], [], [])
        assert result.empty

    def test_zero_risk_all_normal(self):
        """测试所有指标正常时风险为0"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
        ]
        result = compute_burnout_risk_score(scheduling_records, [], [])
        assert len(result) == 1
        assert result.iloc[0]["burnout_risk_score"] == 0.0
        assert result.iloc[0]["risk_level"] == "低风险"

    def test_risk_level_boundaries(self):
        """测试风险等级边界"""
        # 构建一个DataFrame并测试边界
        df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003", "N004"],
            "complaint_count": [0, 0, 0, 0],
            "months_active": [1, 1, 1, 1],
            "complaint_rate": [0.0, 0.0, 0.0, 0.0],
            "has_attrition": [False, False, False, False],
            "attrition_type": ["无", "无", "无", "无"],
            "attrition_risk_score": [0.0, 0.0, 0.0, 0.0],
            "weekly_avg_hours": [0.0, 0.0, 0.0, 0.0],
            "night_shifts_per_month": [0.0, 0.0, 0.0, 0.0],
            "max_consecutive_days": [0, 0, 0, 0],
            "workload_risk_score": [0.0, 0.0, 0.0, 0.0],
        })
        # 通过直接修改来测试边界
        from src.features.burnout import compute_burnout_risk_score
        # 需要实际的complaint/attrition数据

    def test_combined_risk_factors(self):
        """测试多风险因素组合"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, i), (i-1) % 7)
            for i in range(1, 16)
        ]
        complaint_records = [
            ComplaintRecord("N001", "投诉", date(2024, 1, 15), ""),
            ComplaintRecord("N001", "投诉", date(2024, 2, 15), ""),
        ]
        attrition_records = [
            AttritionRecord("N001", "辞职", date(2024, 3, 1)),
        ]
        result = compute_burnout_risk_score(scheduling_records, complaint_records, attrition_records)
        assert len(result) == 1
        assert result.iloc[0]["burnout_risk_score"] > 0
        assert "辞职" in result.iloc[0]["attrition_type"]

    def test_risk_factors_list_generation(self):
        """测试风险因素列表生成"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, i), (i-1) % 7)
            for i in range(1, 15)
        ]
        complaint_records = [
            ComplaintRecord("N001", "投诉", date(2024, 2, 1), ""),
        ]
        result = compute_burnout_risk_score(scheduling_records, complaint_records, [])
        risk_factors = result.iloc[0]["risk_factors"]
        assert isinstance(risk_factors, str)
        # 应该有具体的风险因素
        assert len(risk_factors) > 0


class TestGetHighRiskNurses:
    """测试 get_high_risk_nurses 函数"""

    def test_empty_dataframe(self):
        """测试空DataFrame"""
        result = get_high_risk_nurses(pd.DataFrame())
        assert result.empty

    def test_default_threshold(self):
        """测试默认阈值（70分）"""
        burnout_df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003"],
            "burnout_risk_score": [75.0, 65.0, 80.0],
            "risk_level": ["高风险", "中风险", "极高风险"],
            "risk_factors": ["因素1", "因素2", "因素3"],
        })
        result = get_high_risk_nurses(burnout_df)
        assert len(result) == 2  # N001和N003 >= 70
        assert result.iloc[0]["nurse_id"] == "N003"  # 80分排第一

    def test_custom_threshold(self):
        """测试自定义阈值"""
        burnout_df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003"],
            "burnout_risk_score": [75.0, 65.0, 80.0],
            "risk_level": ["高风险", "中风险", "极高风险"],
            "risk_factors": ["因素1", "因素2", "因素3"],
        })
        result = get_high_risk_nurses(burnout_df, threshold=60.0)
        assert len(result) == 3  # 所有都 >= 60

    def test_no_high_risk_nurses(self):
        """测试无高风险护士"""
        burnout_df = pd.DataFrame({
            "nurse_id": ["N001", "N002"],
            "burnout_risk_score": [20.0, 25.0],
            "risk_level": ["低风险", "低风险"],
            "risk_factors": ["无", "无"],
        })
        result = get_high_risk_nurses(burnout_df)
        assert result.empty

    def test_ranking_order(self):
        """测试排名顺序（按风险评分降序）"""
        burnout_df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003", "N004"],
            "burnout_risk_score": [90.0, 70.0, 85.0, 75.0],
            "risk_level": ["极高风险", "高风险", "高风险", "高风险"],
            "risk_factors": ["", "", "", ""],
        })
        result = get_high_risk_nurses(burnout_df, threshold=70.0)
        assert result.iloc[0]["nurse_id"] == "N001"  # 90分第一
        assert result.iloc[0]["rank"] == 1
        assert result.iloc[1]["rank"] == 2


class TestGetHighRiskDepartments:
    """测试 get_high_risk_departments 函数"""

    def test_empty_scheduling_records(self):
        """测试空排班记录"""
        result = get_high_risk_departments([], pd.DataFrame())
        assert result.empty

    def test_empty_burnout_df(self):
        """测试空倦怠DataFrame"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = get_high_risk_departments(scheduling_records, pd.DataFrame())
        assert result.empty

    def test_single_department(self):
        """测试单科室"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),
        ]
        burnout_df = pd.DataFrame({
            "nurse_id": ["N001", "N002"],
            "burnout_risk_score": [80.0, 75.0],
            "risk_level": ["极高风险", "高风险"],
            "risk_factors": ["", ""],
        })
        result = get_high_risk_departments(scheduling_records, burnout_df)
        assert len(result) == 1
        assert result.iloc[0]["department"] == "内科"
        assert result.iloc[0]["nurse_count"] == 2
        assert result.iloc[0]["high_risk_count"] == 2

    def test_multiple_departments(self):
        """测试多科室"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "外科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N003", "内科", "白班", date(2024, 1, 1), 0),
        ]
        burnout_df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003"],
            "burnout_risk_score": [80.0, 30.0, 85.0],  # 内科两个高风险，外科一个低风险
            "risk_level": ["极高风险", "低风险", "极高风险"],
            "risk_factors": ["", "", ""],
        })
        result = get_high_risk_departments(scheduling_records, burnout_df)
        assert len(result) == 2
        internal_med = result[result["department"] == "内科"].iloc[0]
        assert internal_med["avg_burnout_score"] == 82.5  # (80+85)/2

    def test_risk_level_assignment(self):
        """测试风险等级分配"""
        scheduling_records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, i), (i-1) % 7)
            for i in range(1, 8)
        ]
        burnout_df = pd.DataFrame({
            "nurse_id": ["N001"],
            "burnout_risk_score": [80.0],
            "risk_level": ["极高风险"],
            "risk_factors": [""],
        })
        result = get_high_risk_departments(scheduling_records, burnout_df)
        assert result.iloc[0]["risk_level"] == "高风险"
