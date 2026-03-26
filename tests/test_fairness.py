"""
单元测试 - 组内公平性计算模块

测试 features/fairness.py 中的公平性计算功能。
"""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from src.data_models import SchedulingRecord
from src.features.fairness import (
    compute_deviation_from_group_mean,
    compute_fairness_score,
    compute_group_mean_hours,
    compute_intra_group_inequality,
    group_nurses_by_department,
    get_group_fairness_summary,
    get_unfairness_nurses,
)


class TestGroupNursesByDepartment:
    """测试 group_nurses_by_department 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        result = group_nurses_by_department([])
        assert result == {}

    def test_single_department(self):
        """测试单科室分组"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N003", "内科", "夜班", date(2024, 1, 1), 0),
        ]
        result = group_nurses_by_department(records)
        assert len(result) == 1
        assert "内科" in result
        assert set(result["内科"]) == {"N001", "N002", "N003"}

    def test_multiple_departments(self):
        """测试多科室分组"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N003", "外科", "白班", date(2024, 1, 1), 0),
        ]
        result = group_nurses_by_department(records)
        assert len(result) == 2
        assert set(result["内科"]) == {"N001", "N002"}
        assert set(result["外科"]) == {"N003"}

    def test_nurse_multiple_records_same_department(self):
        """测试同一护士多条记录只出现一次"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 3), 2),
        ]
        result = group_nurses_by_department(records)
        assert len(result["内科"]) == 1
        assert result["内科"][0] == "N001"


class TestComputeGroupMeanHours:
    """测试 compute_group_mean_hours 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        result = compute_group_mean_hours([], {})
        assert result.empty
        assert list(result.columns) == ["group_name", "mean_hours", "nurse_count"]

    def test_single_group(self):
        """测试单组计算"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),  # 8小时
            SchedulingRecord("N001", "夜班", "内科", date(2024, 1, 2), 1),  # 12小时
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),  # 8小时
        ]
        group_mapping = {"内科": ["N001", "N002"]}
        result = compute_group_mean_hours(records, group_mapping)
        assert len(result) == 1
        assert result.iloc[0]["group_name"] == "内科"
        assert result.iloc[0]["nurse_count"] == 2

    def test_multiple_groups(self):
        """测试多组计算"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "外科", "白班", date(2024, 1, 1), 0),
        ]
        group_mapping = {"内科": ["N001"], "外科": ["N002"]}
        result = compute_group_mean_hours(records, group_mapping)
        assert len(result) == 2

    def test_group_with_missing_nurse(self):
        """测试组内有不存在护士的情况"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        group_mapping = {"内科": ["N001", "N999"]}  # N999不存在
        result = compute_group_mean_hours(records, group_mapping)
        assert len(result) == 1
        assert result.iloc[0]["nurse_count"] == 1  # 只有N001有效


class TestComputeDeviationFromGroupMean:
    """测试 compute_deviation_from_group_mean 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        result = compute_deviation_from_group_mean([], {})
        assert result.empty
        expected_cols = ["nurse_id", "group_name", "personal_hours", "group_mean_hours", "deviation_hours", "deviation_ratio"]
        assert list(result.columns) == expected_cols

    def test_equal_hours_deviation_zero(self):
        """测试工时相等时偏离为0"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),  # 8小时
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),  # 8小时
        ]
        group_mapping = {"内科": ["N001", "N002"]}
        result = compute_deviation_from_group_mean(records, group_mapping)
        assert len(result) == 2
        for _, row in result.iterrows():
            assert row["deviation_hours"] == 0.0
            assert row["deviation_ratio"] == 0.0

    def test_unequal_hours_deviation(self):
        """测试工时不同时偏离"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),  # 8小时
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),  # 8小时
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),  # 8小时
        ]
        # N001: 16小时, N002: 8小时, 均值: 12小时
        group_mapping = {"内科": ["N001", "N002"]}
        result = compute_deviation_from_group_mean(records, group_mapping)
        n001_row = result[result["nurse_id"] == "N001"].iloc[0]
        n002_row = result[result["nurse_id"] == "N002"].iloc[0]
        assert n001_row["personal_hours"] == 16.0
        assert n001_row["group_mean_hours"] == 12.0
        assert n001_row["deviation_hours"] == 4.0
        assert n002_row["deviation_hours"] == -4.0

    def test_deviation_ratio_calculation(self):
        """测试偏离比例计算"""
        records = [
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 1), 0),  # 12小时
            SchedulingRecord("N002", "内科", "夜班", date(2024, 1, 1), 0),  # 12小时
        ]
        # 两人都是12小时，均值12，偏离0，比例0%
        group_mapping = {"内科": ["N001", "N002"]}
        result = compute_deviation_from_group_mean(records, group_mapping)
        for _, row in result.iterrows():
            assert row["deviation_ratio"] == 0.0


class TestComputeFairnessScore:
    """测试 compute_fairness_score 函数"""

    def test_empty_dataframe(self):
        """测试空DataFrame"""
        df = pd.DataFrame(columns=["nurse_id", "deviation_ratio"])
        result = compute_fairness_score(df)
        assert result.empty

    def test_zero_deviation(self):
        """测试偏离为0时得满分"""
        df = pd.DataFrame({
            "nurse_id": ["N001"],
            "deviation_ratio": [0.0],
        })
        result = compute_fairness_score(df)
        assert result.iloc[0]["fairness_score"] == 100.0

    def test_deviation_within_5_percent(self):
        """测试偏离在5%以内得高分"""
        df = pd.DataFrame({
            "nurse_id": ["N001"],
            "deviation_ratio": [5.0],
        })
        result = compute_fairness_score(df)
        # 5%时，分数 = 100 - (5/5)*5 = 95
        assert result.iloc[0]["fairness_score"] == 95.0

    def test_deviation_5_to_10_percent(self):
        """测试偏离在5%-10%之间"""
        df = pd.DataFrame({
            "nurse_id": ["N001"],
            "deviation_ratio": [10.0],
        })
        result = compute_fairness_score(df)
        # 10%时，分数 = 95 - ((10-5)/5)*15 = 80
        assert result.iloc[0]["fairness_score"] == 80.0

    def test_deviation_10_to_20_percent(self):
        """测试偏离在10%-20%之间"""
        df = pd.DataFrame({
            "nurse_id": ["N001"],
            "deviation_ratio": [20.0],
        })
        result = compute_fairness_score(df)
        # 20%时，分数 = 80 - ((20-10)/10)*20 = 60
        assert result.iloc[0]["fairness_score"] == 60.0

    def test_deviation_over_20_percent(self):
        """测试偏离超过20%急剧下降"""
        df = pd.DataFrame({
            "nurse_id": ["N001"],
            "deviation_ratio": [30.0],
        })
        result = compute_fairness_score(df)
        # 30%时，分数 = max(0, 60 - (30-20)*3) = 30
        assert result.iloc[0]["fairness_score"] == 30.0

    def test_negative_deviation(self):
        """测试负偏离（低于均值）"""
        df = pd.DataFrame({
            "nurse_id": ["N001"],
            "deviation_ratio": [-10.0],
        })
        result = compute_fairness_score(df)
        # 负偏离取绝对值计算，分数同正偏离
        assert result.iloc[0]["fairness_score"] == 80.0

    def test_multiple_nurses(self):
        """测试多个护士"""
        df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003"],
            "deviation_ratio": [0.0, 10.0, 30.0],
        })
        result = compute_fairness_score(df)
        assert result.iloc[0]["fairness_score"] == 100.0
        assert result.iloc[1]["fairness_score"] == 80.0
        assert result.iloc[2]["fairness_score"] == 30.0


class TestGetGroupFairnessSummary:
    """测试 get_group_fairness_summary 函数"""

    def test_empty_dataframe(self):
        """测试空DataFrame"""
        result = get_group_fairness_summary(pd.DataFrame(), {})
        assert result.empty
        expected_cols = ["group_name", "avg_fairness_score", "fairness_std", "high_risk_count", "total_nurses"]
        assert list(result.columns) == expected_cols

    def test_single_group_summary(self):
        """测试单组汇总"""
        fairness_df = pd.DataFrame({
            "nurse_id": ["N001", "N002"],
            "group_name": ["内科", "内科"],
            "fairness_score": [100.0, 59.9],
        })
        group_mapping = {"内科": ["N001", "N002"]}
        result = get_group_fairness_summary(fairness_df, group_mapping)
        assert len(result) == 1
        assert result.iloc[0]["group_name"] == "内科"
        assert result.iloc[0]["avg_fairness_score"] == 80.0  # (100+59.9)/2 = 79.95 -> rounds to 80.0
        assert result.iloc[0]["high_risk_count"] == 1  # 低于60分
        assert result.iloc[0]["total_nurses"] == 2

    def test_high_risk_threshold(self):
        """测试高风险阈值（<60分）"""
        fairness_df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003"],
            "group_name": ["内科", "内科", "内科"],
            "fairness_score": [59.9, 60.0, 100.0],
        })
        group_mapping = {"内科": ["N001", "N002", "N003"]}
        result = get_group_fairness_summary(fairness_df, group_mapping)
        assert result.iloc[0]["high_risk_count"] == 1  # 只有N001(<60)

    def test_multiple_groups_summary(self):
        """测试多组汇总"""
        fairness_df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003", "N004"],
            "group_name": ["内科", "内科", "外科", "外科"],
            "fairness_score": [80.0, 90.0, 50.0, 55.0],
        })
        group_mapping = {"内科": ["N001", "N002"], "外科": ["N003", "N004"]}
        result = get_group_fairness_summary(fairness_df, group_mapping)
        assert len(result) == 2
        internal_med = result[result["group_name"] == "内科"].iloc[0]
        surgery = result[result["group_name"] == "外科"].iloc[0]
        assert internal_med["avg_fairness_score"] == 85.0
        assert surgery["avg_fairness_score"] == 52.5


class TestGetUnfairnessNurses:
    """测试 get_unfairness_nurses 函数"""

    def test_empty_dataframe(self):
        """测试空DataFrame"""
        result = get_unfairness_nurses(pd.DataFrame())
        assert result.empty
        expected_cols = ["nurse_id", "group_name", "fairness_score", "personal_hours", "group_mean_hours", "deviation_hours", "deviation_ratio"]
        assert list(result.columns) == expected_cols

    def test_threshold_filter(self):
        """测试阈值过滤"""
        fairness_df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003"],
            "group_name": ["内科", "内科", "内科"],
            "fairness_score": [50.0, 59.9, 60.0],
            "personal_hours": [10.0, 10.0, 10.0],
            "group_mean_hours": [10.0, 10.0, 10.0],
            "deviation_hours": [0.0, 0.0, 0.0],
            "deviation_ratio": [0.0, 0.0, 0.0],
        })
        result = get_unfairness_nurses(fairness_df, threshold=60.0)
        assert len(result) == 2  # N001和N002低于60

    def test_sorted_by_fairness_score(self):
        """测试结果按公平感分数排序"""
        fairness_df = pd.DataFrame({
            "nurse_id": ["N001", "N002", "N003"],
            "group_name": ["内科", "内科", "内科"],
            "fairness_score": [30.0, 10.0, 50.0],
            "personal_hours": [10.0, 10.0, 10.0],
            "group_mean_hours": [10.0, 10.0, 10.0],
            "deviation_hours": [0.0, 0.0, 0.0],
            "deviation_ratio": [0.0, 0.0, 0.0],
        })
        result = get_unfairness_nurses(fairness_df, threshold=60.0)
        assert result.iloc[0]["nurse_id"] == "N002"  # 最低分
        assert result.iloc[1]["nurse_id"] == "N001"
        assert result.iloc[2]["nurse_id"] == "N003"


class TestComputeIntraGroupInequality:
    """测试 compute_intra_group_inequality 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        fairness_df, group_summary = compute_intra_group_inequality([])
        assert fairness_df.empty
        assert group_summary.empty

    def test_integration_flow(self):
        """测试完整流程"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "白班", "内科", date(2024, 1, 2), 1),
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),
        ]
        fairness_df, group_summary = compute_intra_group_inequality(records)
        assert len(fairness_df) == 2
        assert len(group_summary) == 1
        assert "fairness_score" in fairness_df.columns
        assert group_summary.iloc[0]["group_name"] == "内科"

    def test_fairness_score_in_result(self):
        """测试结果包含公平感评分"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),
        ]
        fairness_df, _ = compute_intra_group_inequality(records)
        assert "fairness_score" in fairness_df.columns
        # 两人工时相同，偏离0，得分100
        for _, row in fairness_df.iterrows():
            assert row["fairness_score"] == 100.0
