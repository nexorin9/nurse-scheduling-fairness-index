"""
单元测试 - 数据模型模块

测试 data_models.py 中的数据结构、CSV读取和数据校验功能。
"""

import csv
import os
import tempfile
from datetime import date

import pytest

from src.data_models import (
    AttritionRecord,
    ComplaintRecord,
    SchedulingRecord,
    filter_attrition_by_departments,
    filter_by_department,
    filter_complaints_by_departments,
    read_attrition_csv,
    read_complaint_csv,
    read_scheduling_csv,
    validate_scheduling_data,
)


class TestSchedulingRecord:
    """测试 SchedulingRecord 数据类"""

    def test_create_scheduling_record(self):
        """测试创建排班记录"""
        rec = SchedulingRecord(
            nurse_id="N001",
            department="内科",
            shift_type="白班",
            date=date(2024, 1, 1),
            weekday=0,
        )
        assert rec.nurse_id == "N001"
        assert rec.department == "内科"
        assert rec.shift_type == "白班"
        assert rec.date == date(2024, 1, 1)
        assert rec.weekday == 0

    def test_scheduling_record_weekday_values(self):
        """测试 weekday 取值范围"""
        for weekday in range(7):
            rec = SchedulingRecord(
                nurse_id="N001",
                department="内科",
                shift_type="白班",
                date=date(2024, 1, 1),
                weekday=weekday,
            )
            assert rec.weekday == weekday


class TestComplaintRecord:
    """测试 ComplaintRecord 数据类"""

    def test_create_complaint_record(self):
        """测试创建投诉记录"""
        rec = ComplaintRecord(
            nurse_id="N001",
            complaint_type="排班不公平",
            date=date(2024, 1, 15),
            description="连续值夜班太多",
        )
        assert rec.nurse_id == "N001"
        assert rec.complaint_type == "排班不公平"
        assert rec.date == date(2024, 1, 15)
        assert rec.description == "连续值夜班太多"

    def test_complaint_record_empty_description(self):
        """测试投诉记录描述可为空"""
        rec = ComplaintRecord(
            nurse_id="N001",
            complaint_type="其他",
            date=date(2024, 1, 15),
            description="",
        )
        assert rec.description == ""


class TestAttritionRecord:
    """测试 AttritionRecord 数据类"""

    def test_create_attrition_record(self):
        """测试创建离职记录"""
        rec = AttritionRecord(
            nurse_id="N001",
            attrition_type="辞职",
            date=date(2024, 6, 1),
        )
        assert rec.nurse_id == "N001"
        assert rec.attrition_type == "辞职"
        assert rec.date == date(2024, 6, 1)


class TestReadSchedulingCSV:
    """测试 read_scheduling_csv 函数"""

    def test_read_valid_scheduling_csv(self):
        """测试读取有效的排班CSV"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            writer = csv.DictWriter(
                f, fieldnames=["nurse_id", "department", "shift_type", "date", "weekday"]
            )
            writer.writeheader()
            writer.writerow({
                "nurse_id": "N001",
                "department": "内科",
                "shift_type": "白班",
                "date": "2024-01-01",
                "weekday": "0",
            })
            writer.writerow({
                "nurse_id": "N001",
                "department": "内科",
                "shift_type": "夜班",
                "date": "2024-01-02",
                "weekday": "1",
            })
            temp_path = f.name

        try:
            records = read_scheduling_csv(temp_path)
            assert len(records) == 2
            assert records[0].nurse_id == "N001"
            assert records[0].department == "内科"
            assert records[0].shift_type == "白班"
            assert records[0].date == date(2024, 1, 1)
            assert records[0].weekday == 0
            assert records[1].shift_type == "夜班"
        finally:
            os.unlink(temp_path)

    def test_read_scheduling_csv_file_not_found(self):
        """测试读取不存在的文件"""
        with pytest.raises(FileNotFoundError):
            read_scheduling_csv("nonexistent_file.csv")

    def test_read_scheduling_csv_invalid_format(self):
        """测试读取格式错误的CSV"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write("nurse_id,department,shift_type,date,weekday\n")
            f.write("N001,内科,白班,invalid-date,0\n")
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="排班数据格式错误"):
                read_scheduling_csv(temp_path)
        finally:
            os.unlink(temp_path)


class TestReadComplaintCSV:
    """测试 read_complaint_csv 函数"""

    def test_read_valid_complaint_csv(self):
        """测试读取有效的投诉CSV"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            writer = csv.DictWriter(f, fieldnames=["nurse_id", "complaint_type", "date", "description"])
            writer.writeheader()
            writer.writerow({
                "nurse_id": "N001",
                "complaint_type": "排班不公平",
                "date": "2024-01-15",
                "description": "连续值夜班太多",
            })
            temp_path = f.name

        try:
            records = read_complaint_csv(temp_path)
            assert len(records) == 1
            assert records[0].nurse_id == "N001"
            assert records[0].complaint_type == "排班不公平"
            assert records[0].date == date(2024, 1, 15)
            assert records[0].description == "连续值夜班太多"
        finally:
            os.unlink(temp_path)

    def test_read_complaint_csv_missing_description(self):
        """测试读取缺少 description 字段的CSV"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            writer = csv.DictWriter(f, fieldnames=["nurse_id", "complaint_type", "date", "description"])
            writer.writeheader()
            writer.writerow({
                "nurse_id": "N001",
                "complaint_type": "其他",
                "date": "2024-01-15",
                "description": "",
            })
            temp_path = f.name

        try:
            records = read_complaint_csv(temp_path)
            assert len(records) == 1
            assert records[0].description == ""
        finally:
            os.unlink(temp_path)


class TestReadAttritionCSV:
    """测试 read_attrition_csv 函数"""

    def test_read_valid_attrition_csv(self):
        """测试读取有效的离职CSV"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            writer = csv.DictWriter(f, fieldnames=["nurse_id", "attrition_type", "date"])
            writer.writeheader()
            writer.writerow({
                "nurse_id": "N001",
                "attrition_type": "辞职",
                "date": "2024-06-01",
            })
            temp_path = f.name

        try:
            records = read_attrition_csv(temp_path)
            assert len(records) == 1
            assert records[0].nurse_id == "N001"
            assert records[0].attrition_type == "辞职"
            assert records[0].date == date(2024, 6, 1)
        finally:
            os.unlink(temp_path)


class TestValidateSchedulingData:
    """测试 validate_scheduling_data 函数"""

    def test_validate_valid_data(self):
        """测试校验有效数据"""
        records = [
            SchedulingRecord(
                nurse_id="N001",
                department="内科",
                shift_type="白班",
                date=date(2024, 1, 1),
                weekday=0,
            ),
        ]
        errors = validate_scheduling_data(records)
        assert errors == []

    def test_validate_empty_nurse_id(self):
        """测试校验空 nurse_id"""
        records = [
            SchedulingRecord(
                nurse_id="",
                department="内科",
                shift_type="白班",
                date=date(2024, 1, 1),
                weekday=0,
            ),
        ]
        errors = validate_scheduling_data(records)
        assert len(errors) == 1
        assert "nurse_id 不能为空" in errors[0]

    def test_validate_whitespace_nurse_id(self):
        """测试校验空白 nurse_id"""
        records = [
            SchedulingRecord(
                nurse_id="   ",
                department="内科",
                shift_type="白班",
                date=date(2024, 1, 1),
                weekday=0,
            ),
        ]
        errors = validate_scheduling_data(records)
        assert len(errors) == 1
        assert "nurse_id 不能为空" in errors[0]

    def test_validate_empty_department(self):
        """测试校验空 department"""
        records = [
            SchedulingRecord(
                nurse_id="N001",
                department="",
                shift_type="白班",
                date=date(2024, 1, 1),
                weekday=0,
            ),
        ]
        errors = validate_scheduling_data(records)
        assert len(errors) == 1
        assert "department 不能为空" in errors[0]

    def test_validate_invalid_shift_type(self):
        """测试校验无效的班次类型"""
        records = [
            SchedulingRecord(
                nurse_id="N001",
                department="内科",
                shift_type="无效班次",
                date=date(2024, 1, 1),
                weekday=0,
            ),
        ]
        errors = validate_scheduling_data(records)
        assert len(errors) == 1
        assert "班次类型内" in errors[0]

    def test_validate_invalid_weekday(self):
        """测试校验无效的 weekday"""
        records = [
            SchedulingRecord(
                nurse_id="N001",
                department="内科",
                shift_type="白班",
                date=date(2024, 1, 1),
                weekday=7,
            ),
        ]
        errors = validate_scheduling_data(records)
        assert len(errors) == 1
        assert "weekday" in errors[0] and "超出范围" in errors[0]

    def test_validate_future_date(self):
        """测试校验未来日期"""
        future_date = date(2099, 12, 31)
        records = [
            SchedulingRecord(
                nurse_id="N001",
                department="内科",
                shift_type="白班",
                date=future_date,
                weekday=0,
            ),
        ]
        errors = validate_scheduling_data(records)
        assert len(errors) == 1
        assert "未来日期" in errors[0]

    def test_validate_multiple_errors(self):
        """测试校验多个错误"""
        records = [
            SchedulingRecord(
                nurse_id="",
                department="",
                shift_type="无效",
                date=date(2099, 1, 1),
                weekday=10,
            ),
        ]
        errors = validate_scheduling_data(records)
        # 5个错误：空nurse_id、空department、无效shift_type、无效weekday、未来日期
        assert len(errors) == 5

    def test_validate_all_valid_shift_types(self):
        """测试校验所有有效的班次类型"""
        valid_shifts = ["白班", "夜班", "中班", "休息", "班休"]
        for shift in valid_shifts:
            records = [
                SchedulingRecord(
                    nurse_id="N001",
                    department="内科",
                    shift_type=shift,
                    date=date(2024, 1, 1),
                    weekday=0,
                ),
            ]
            errors = validate_scheduling_data(records)
            assert errors == [], f"Shift type {shift} should be valid"


class TestFilterByDepartment:
    """测试 filter_by_department 函数"""

    def test_filter_by_department_list(self):
        """测试按科室列表筛选"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "外科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N003", "内科", "夜班", date(2024, 1, 2), 1),
        ]
        result = filter_by_department(records, ["内科"])
        assert len(result) == 2
        assert all(r.department == "内科" for r in result)

    def test_filter_by_department_string(self):
        """测试按逗号分隔的科室字符串筛选"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N002", "外科", "白班", date(2024, 1, 1), 0),
            SchedulingRecord("N003", "儿科", "夜班", date(2024, 1, 2), 1),
        ]
        result = filter_by_department(records, "内科,外科")
        assert len(result) == 2
        assert all(r.department in {"内科", "外科"} for r in result)

    def test_filter_by_department_empty_list(self):
        """测试空列表返回空结果"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = filter_by_department(records, [])
        assert len(result) == 0

    def test_filter_by_department_no_match(self):
        """测试没有匹配时返回空"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = filter_by_department(records, ["外科"])
        assert len(result) == 0

    def test_filter_by_department_duplicate_removal(self):
        """测试科室去重"""
        records = [
            SchedulingRecord("N001", "内科", "白班", date(2024, 1, 1), 0),
        ]
        result = filter_by_department(records, ["内科", "内科", "内科"])
        assert len(result) == 1


class TestFilterComplaintsByDepartments:
    """测试 filter_complaints_by_departments 函数"""

    def test_filter_complaints_by_nurse_ids(self):
        """测试按护士ID筛选投诉"""
        complaints = [
            ComplaintRecord("N001", "排班不公平", date(2024, 1, 15), ""),
            ComplaintRecord("N002", "加班未补贴", date(2024, 1, 16), ""),
            ComplaintRecord("N003", "其他", date(2024, 1, 17), ""),
        ]
        result = filter_complaints_by_departments(complaints, {"N001", "N002"})
        assert len(result) == 2
        assert all(c.nurse_id in {"N001", "N002"} for c in result)

    def test_filter_complaints_empty_nurse_ids(self):
        """测试空护士ID集合"""
        complaints = [
            ComplaintRecord("N001", "排班不公平", date(2024, 1, 15), ""),
        ]
        result = filter_complaints_by_departments(complaints, set())
        assert len(result) == 0


class TestFilterAttritionByDepartments:
    """测试 filter_attrition_by_departments 函数"""

    def test_filter_attrition_by_nurse_ids(self):
        """测试按护士ID筛选离职记录"""
        attrition = [
            AttritionRecord("N001", "辞职", date(2024, 6, 1)),
            AttritionRecord("N002", "调岗", date(2024, 6, 15)),
        ]
        result = filter_attrition_by_departments(attrition, {"N001"})
        assert len(result) == 1
        assert result[0].nurse_id == "N001"

    def test_filter_attrition_empty_nurse_ids(self):
        """测试空护士ID集合"""
        attrition = [
            AttritionRecord("N001", "辞职", date(2024, 6, 1)),
        ]
        result = filter_attrition_by_departments(attrition, set())
        assert len(result) == 0


class TestEdgeCases:
    """边界情况测试"""

    def test_empty_records_list(self):
        """测试空记录列表"""
        errors = validate_scheduling_data([])
        assert errors == []

    def test_large_dataset(self):
        """测试大数据集"""
        records = [
            SchedulingRecord(
                nurse_id=f"N{i:04d}",
                department="内科",
                shift_type="白班",
                date=date(2024, 1, 1),
                weekday=0,
            )
            for i in range(1000)
        ]
        errors = validate_scheduling_data(records)
        assert errors == []
