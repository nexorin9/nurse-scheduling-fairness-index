"""
数据模型模块 - 排班数据结构定义

定义排班记录、投诉记录、离职记录的数据结构，以及CSV读取和数据校验功能。
"""

import csv
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import List, Optional


@dataclass
class SchedulingRecord:
    """排班记录

    Attributes:
        nurse_id: 护士ID
        department: 科室
        shift_type: 班次类型（如 "白班"、"夜班"、"中班"）
        date: 日期
        weekday: 星期几（0=周一，6=周日）
    """
    nurse_id: str
    department: str
    shift_type: str
    date: date
    weekday: int  # 0=周一, 6=周日


@dataclass
class ComplaintRecord:
    """投诉记录

    Attributes:
        nurse_id: 护士ID
        complaint_type: 投诉类型（如 "排班不公平"、"加班未补贴"）
        date: 日期
        description: 投诉描述
    """
    nurse_id: str
    complaint_type: str
    date: date
    description: str


@dataclass
class AttritionRecord:
    """离职记录

    Attributes:
        nurse_id: 护士ID
        attrition_type: 离职类型（如 "辞职"、"调岗"、"退休"）
        date: 日期
    """
    nurse_id: str
    attrition_type: str
    date: date


def read_scheduling_csv(filepath: str) -> List[SchedulingRecord]:
    """读取排班CSV文件

    CSV格式:
        nurse_id,department,shift_type,date,weekday
        N001,内科,白班,2024-01-01,0
        N001,内科,夜班,2024-01-02,1

    Args:
        filepath: CSV文件路径

    Returns:
        SchedulingRecord列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 数据格式错误
    """
    records = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                rec = SchedulingRecord(
                    nurse_id=row['nurse_id'],
                    department=row['department'],
                    shift_type=row['shift_type'],
                    date=datetime.strptime(row['date'], '%Y-%m-%d').date(),
                    weekday=int(row['weekday'])
                )
                records.append(rec)
            except (KeyError, ValueError) as e:
                raise ValueError(f"排班数据格式错误，行: {row}, 错误: {e}")
    return records


def read_complaint_csv(filepath: str) -> List[ComplaintRecord]:
    """读取投诉CSV文件

    CSV格式:
        nurse_id,complaint_type,date,description
        N001,排班不公平,2024-01-15,因为连续值夜班太多

    Args:
        filepath: CSV文件路径

    Returns:
        ComplaintRecord列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 数据格式错误
    """
    records = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                rec = ComplaintRecord(
                    nurse_id=row['nurse_id'],
                    complaint_type=row['complaint_type'],
                    date=datetime.strptime(row['date'], '%Y-%m-%d').date(),
                    description=row.get('description', '')
                )
                records.append(rec)
            except (KeyError, ValueError) as e:
                raise ValueError(f"投诉数据格式错误，行: {row}, 错误: {e}")
    return records


def read_attrition_csv(filepath: str) -> List[AttritionRecord]:
    """读取离职记录CSV文件

    CSV格式:
        nurse_id,attrition_type,date
        N001,辞职,2024-06-01

    Args:
        filepath: CSV文件路径

    Returns:
        AttritionRecord列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 数据格式错误
    """
    records = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                rec = AttritionRecord(
                    nurse_id=row['nurse_id'],
                    attrition_type=row['attrition_type'],
                    date=datetime.strptime(row['date'], '%Y-%m-%d').date()
                )
                records.append(rec)
            except (KeyError, ValueError) as e:
                raise ValueError(f"离职数据格式错误，行: {row}, 错误: {e}")
    return records


def validate_scheduling_data(records: List[SchedulingRecord]) -> List[str]:
    """校验排班数据

    检查以下规则:
    - nurse_id 不能为空
    - department 不能为空
    - shift_type 必须在允许的班次类型内
    - weekday 必须在 0-6 范围内
    - 日期不能是未来日期

    Args:
        records: 排班记录列表

    Returns:
        错误信息列表（空列表表示校验通过）
    """
    errors = []
    valid_shift_types = {"白班", "夜班", "中班", "休息", "班休"}
    today = date.today()

    for i, rec in enumerate(records):
        if not rec.nurse_id or not rec.nurse_id.strip():
            errors.append(f"行{i+1}: nurse_id 不能为空")

        if not rec.department or not rec.department.strip():
            errors.append(f"行{i+1}: department 不能为空")

        if rec.shift_type not in valid_shift_types:
            errors.append(f"行{i+1}: shift_type '{rec.shift_type}' 不在允许的班次类型内 {valid_shift_types}")

        if not 0 <= rec.weekday <= 6:
            errors.append(f"行{i+1}: weekday {rec.weekday} 超出范围 0-6")

        if rec.date > today:
            errors.append(f"行{i+1}: 日期 {rec.date} 是未来日期")

    return errors


def filter_by_department(
    records: List[SchedulingRecord],
    departments: List[str],
) -> List[SchedulingRecord]:
    """按科室筛选排班记录

    支持多科室筛选，科室名称会去除首尾空白。

    Args:
        records: 排班记录列表
        departments: 科室名称列表（支持逗号分隔的字符串）

    Returns:
        筛选后的排班记录列表

    Example:
        >>> records = filter_by_department(all_records, ["内科", "外科"])
        >>> records = filter_by_department(all_records, "内科,外科")  # 字符串也会被处理
    """
    # 如果传入的是字符串（逗号分隔），先转换为列表
    if isinstance(departments, str):
        departments = [d.strip() for d in departments.split(',')]

    # 去重
    dept_set = set(departments)

    return [r for r in records if r.department in dept_set]


def filter_complaints_by_departments(
    complaints: List[ComplaintRecord],
    nurse_ids: set,
) -> List[ComplaintRecord]:
    """根据护士ID集合筛选投诉记录

    用于在按科室筛选后，进一步筛选属于该科室护士的投诉记录。

    Args:
        complaints: 投诉记录列表
        nurse_ids: 护士ID集合

    Returns:
        筛选后的投诉记录列表
    """
    return [c for c in complaints if c.nurse_id in nurse_ids]


def filter_attrition_by_departments(
    attrition: List[AttritionRecord],
    nurse_ids: set,
) -> List[AttritionRecord]:
    """根据护士ID集合筛选离职记录

    用于在按科室筛选后，进一步筛选属于该科室护士的离职记录。

    Args:
        attrition: 离职记录列表
        nurse_ids: 护士ID集合

    Returns:
        筛选后的离职记录列表
    """
    return [a for a in attrition if a.nurse_id in nurse_ids]
