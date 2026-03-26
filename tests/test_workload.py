"""
单元测试 - 个人工时统计模块

测试 features/workload.py 中的工时统计功能。
"""

from datetime import date

import pandas as pd
import pytest

from src.data_models import SchedulingRecord
from src.features.workload import (
    get_consecutive_workdays_per_nurse,
    get_holiday_shifts_per_nurse,
    get_shift_hours,
    get_shift_type_counts_per_nurse,
    get_total_hours_per_nurse,
    get_weekly_hours_distribution,
    is_holiday,
    is_weekend,
)


class TestGetShiftHours:
    """测试 get_shift_hours 函数"""

    def test_known_shift_types(self):
        """测试已知的班次类型"""
        assert get_shift_hours("白班") == 8
        assert get_shift_hours("夜班") == 12
        assert get_shift_hours("中班") == 8
        assert get_shift_hours("休息") == 0
        assert get_shift_hours("班休") == 0

    def test_unknown_shift_type(self):
        """测试未知的班次类型返回0"""
        assert get_shift_hours("未知班次") == 0
        assert get_shift_hours("") == 0


class TestIsWeekend:
    """测试 is_weekend 函数"""

    def test_weekend_days(self):
        """测试周末日期"""
        assert is_weekend(5) is True  # 周六
        assert is_weekend(6) is True  # 周日

    def test_weekdays(self):
        """测试工作日"""
        for weekday in range(5):
            assert is_weekend(weekday) is False


class TestIsHoliday:
    """测试 is_holiday 函数"""

    def test_known_holidays(self):
        """测试已知节假日"""
        assert is_holiday(date(2024, 1, 1)) is True  # 元旦
        assert is_holiday(date(2024, 5, 1)) is True  # 劳动节
        assert is_holiday(date(2024, 10, 1)) is True  # 国庆节

    def test_non_holiday(self):
        """测试非节假日"""
        assert is_holiday(date(2024, 3, 15)) is False
        assert is_holiday(date(2024, 6, 1)) is False


class TestGetTotalHoursPerNurse:
    """测试 get_total_hours_per_nurse 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        result = get_total_hours_per_nurse([])
        assert result.empty
        assert list(result.columns) == ["nurse_id", "total_hours"]

    def test_single_nurse(self):
        """测试单个护士"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "休息", date(2024, 1, 3), 2),
        ]
        result = get_total_hours_per_nurse(records)
        assert len(result) == 1
        assert result.iloc[0]["nurse_id"] == "N001"
        assert result.iloc[0]["total_hours"] == 20  # 8 + 12 + 0

    def test_multiple_nurses(self):
        """测试多个护士"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
            SchedulingRecord("N002", "内科", "夜班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "内科", "夜班", date(2024, 1, 2), 1),
        ]
        result = get_total_hours_per_nurse(records)
        assert len(result) == 2
        n001_hours = result[result["nurse_id"] == "N001"].iloc[0]["total_hours"]
        n002_hours = result[result["nurse_id"] == "N002"].iloc[0]["total_hours"]
        assert n001_hours == 16  # 8 + 8
        assert n002_hours == 24  # 12 + 12


class TestGetShiftTypeCountsPerNurse:
    """测试 get_shift_type_counts_per_nurse 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        result = get_shift_type_counts_per_nurse([])
        assert result.empty
        assert "nurse_id" in result.columns
        assert "白班" in result.columns
        assert "夜班" in result.columns

    def test_single_nurse_counts(self):
        """测试单个护士各班次计数"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "夜班", date(2024, 1, 3), 2),
            SchedulingRecord("N001", "内科", "休息", date(2024, 1, 4), 3),
        ]
        result = get_shift_type_counts_per_nurse(records)
        assert len(result) == 1
        row = result.iloc[0]
        assert row["nurse_id"] == "N001"
        assert row["白班"] == 2
        assert row["夜班"] == 1
        assert row["休息"] == 1

    def test_all_shift_types_present(self):
        """测试所有班次类型都存在"""
        records = [
            SchedulingRecord("N001", "内科", shift, date(2024, 1, i + 1), i % 7)
            for i, shift in enumerate(["白班", "夜班", "中班", "休息", "班休"])
        ]
        result = get_shift_type_counts_per_nurse(records)
        row = result.iloc[0]
        assert row["白班"] == 1
        assert row["夜班"] == 1
        assert row["中班"] == 1
        assert row["休息"] == 1
        assert row["班休"] == 1


class TestGetHolidayShiftsPerNurse:
    """测试 get_holiday_shifts_per_nurse 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        result = get_holiday_shifts_per_nurse([])
        assert result.empty
        assert list(result.columns) == ["nurse_id", "holiday_shifts", "weekend_shifts"]

    def test_holiday_shifts(self):
        """测试节假日值班统计"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),  # 元旦
            SchedulingRecord("N001", "内科", "夜班", date(2024, 5, 1), 2),  # 劳动节
            SchedulingRecord("N001", "内科", "白班", date(2024, 10, 1), 1),  # 国庆节
        ]
        result = get_holiday_shifts_per_nurse(records)
        assert len(result) == 1
        assert result.iloc[0]["holiday_shifts"] == 3
        assert result.iloc[0]["weekend_shifts"] == 0

    def test_weekend_shifts(self):
        """测试周末值班统计"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 6), 5),  # 周六
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 7), 6),  # 周日
        ]
        result = get_holiday_shifts_per_nurse(records)
        assert len(result) == 1
        assert result.iloc[0]["holiday_shifts"] == 0
        assert result.iloc[0]["weekend_shifts"] == 2

    def test_no_holiday_or_weekend_shifts(self):
        """测试无节假日和周末值班"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 3, 4), 0),  # 周一
            SchedulingRecord("N001", "内科", "白班", date(2024, 3, 5), 1),  # 周二
        ]
        result = get_holiday_shifts_per_nurse(records)
        assert len(result) == 1
        assert result.iloc[0]["holiday_shifts"] == 0
        assert result.iloc[0]["weekend_shifts"] == 0

    def test_holiday_takes_precedence(self):
        """测试节假日优先于周末"""
        # 国庆节是10月1日，假设是周二(weekday=1)，但它仍然是节假日
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 10, 1), 1),
        ]
        result = get_holiday_shifts_per_nurse(records)
        assert result.iloc[0]["holiday_shifts"] == 1
        assert result.iloc[0]["weekend_shifts"] == 0


class TestGetConsecutiveWorkdaysPerNurse:
    """测试 get_consecutive_workdays_per_nurse 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        result = get_consecutive_workdays_per_nurse([])
        assert result.empty
        assert list(result.columns) == ["nurse_id", "max_consecutive_days", "total_work_days"]

    def test_single_day(self):
        """测试单天工作"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = get_consecutive_workdays_per_nurse(records)
        assert len(result) == 1
        assert result.iloc[0]["max_consecutive_days"] == 1
        assert result.iloc[0]["total_work_days"] == 1

    def test_consecutive_days(self):
        """测试连续工作天数"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 3), 2),
        ]
        result = get_consecutive_workdays_per_nurse(records)
        assert result.iloc[0]["max_consecutive_days"] == 3
        assert result.iloc[0]["total_work_days"] == 3

    def test_gap_in_consecutive_days(self):
        """测试有间隔的工作日"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "休息", date(2024, 1, 2), 1),  # 休息
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 3), 2),
        ]
        result = get_consecutive_workdays_per_nurse(records)
        assert result.iloc[0]["max_consecutive_days"] == 1
        assert result.iloc[0]["total_work_days"] == 2

    def test_multiple_consecutive_streaks(self):
        """测试多段连续工作"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "休息", date(2024, 1, 3), 2),
            SchedulingRecord("N001", "内科", "休息", date(2024, 1, 4), 3),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 5), 4),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 6), 5),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 7), 6),
        ]
        result = get_consecutive_workdays_per_nurse(records)
        assert result.iloc[0]["max_consecutive_days"] == 3  # 最长连续是最后3天
        assert result.iloc[0]["total_work_days"] == 5

    def test_only_rest_days(self):
        """测试只有休息日"""
        records = [
            SchedulingRecord("N001", "内科", "休息", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "班休", date(2024, 1, 2), 1),
        ]
        result = get_consecutive_workdays_per_nurse(records)
        assert result.iloc[0]["max_consecutive_days"] == 0
        assert result.iloc[0]["total_work_days"] == 0

    def test_multiple_nurses(self):
        """测试多个护士"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
            SchedulingRecord("N002", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = get_consecutive_workdays_per_nurse(records)
        assert len(result) == 2
        n001 = result[result["nurse_id"] == "N001"].iloc[0]
        n002 = result[result["nurse_id"] == "N002"].iloc[0]
        assert n001["max_consecutive_days"] == 2
        assert n002["max_consecutive_days"] == 1


class TestGetWeeklyHoursDistribution:
    """测试 get_weekly_hours_distribution 函数"""

    def test_empty_records(self):
        """测试空记录列表"""
        result = get_weekly_hours_distribution([])
        assert result.empty
        assert list(result.columns) == [
            "nurse_id", "weekly_avg_hours", "weekly_std_hours", "min_weekly_hours", "max_weekly_hours"
        ]

    def test_single_week(self):
        """测试单周数据"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 3), 2),
        ]
        result = get_weekly_hours_distribution(records)
        assert len(result) == 1
        assert result.iloc[0]["nurse_id"] == "N001"
        assert result.iloc[0]["weekly_avg_hours"] == 24.0  # 3 * 8
        assert result.iloc[0]["min_weekly_hours"] == 24.0
        assert result.iloc[0]["max_weekly_hours"] == 24.0

    def test_multiple_weeks(self):
        """测试多周数据"""
        # 2024年1月1日是周一
        records = [
            # 第1周
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 2), 1),
            # 第2周
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 8), 0),
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 9), 1),
        ]
        result = get_weekly_hours_distribution(records)
        assert len(result) == 1
        assert result.iloc[0]["weekly_avg_hours"] == 16.0  # (16 + 16) / 2
        assert result.iloc[0]["min_weekly_hours"] == 16.0
        assert result.iloc[0]["max_weekly_hours"] == 16.0

    def test_single_nurse_single_week(self):
        """测试只有一个护士单周数据"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = get_weekly_hours_distribution(records)
        assert len(result) == 1
        assert result.iloc[0]["weekly_std_hours"] == 0  # 只有一周，标准差为0
