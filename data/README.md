# 示例数据说明

本目录包含用于测试排班公平感分析系统的示例数据。

## 数据文件

| 文件名 | 说明 | 记录数 |
|--------|------|--------|
| `sample_scheduling.csv` | 排班记录 | 3640条 |
| `sample_complaints.csv` | 投诉记录 | 20条 |
| `sample_attrition.csv` | 离职记录 | 3条 |

## 数据格式

### 排班记录 (sample_scheduling.csv)

| 字段 | 类型 | 说明 |
|------|------|------|
| nurse_id | 字符串 | 护士ID，如 N001 |
| department | 字符串 | 科室，如 内科 |
| shift_type | 字符串 | 班次类型：白班/夜班/中班/休息/班休 |
| date | 日期 | 日期，格式 YYYY-MM-DD |
| weekday | 整数 | 星期几，0=周一，6=周日 |

**示例：**
```csv
nurse_id,department,shift_type,date,weekday
N001,内科,白班,2024-01-01,0
N001,内科,夜班,2024-01-02,1
```

### 投诉记录 (sample_complaints.csv)

| 字段 | 类型 | 说明 |
|------|------|------|
| nurse_id | 字符串 | 护士ID |
| complaint_type | 字符串 | 投诉类型：排班不公平/加班未补贴/连续夜班过多/节假日未休/人手不足/其他 |
| date | 日期 | 投诉日期，格式 YYYY-MM-DD |
| description | 字符串 | 投诉详细描述 |

**示例：**
```csv
nurse_id,complaint_type,date,description
N003,连续夜班过多,2024-02-15,2月份连续值了12个夜班，身体吃不消
```

### 离职记录 (sample_attrition.csv)

| 字段 | 类型 | 说明 |
|------|------|------|
| nurse_id | 字符串 | 护士ID |
| attrition_type | 字符串 | 离职类型：辞职/调岗/退休 |
| date | 日期 | 离职日期，格式 YYYY-MM-DD |

**示例：**
```csv
nurse_id,attrition_type,date
N014,辞职,2024-06-01
```

## 数据规模

- **科室**：内科、外科、妇产科（共3个）
- **护士**：共20人（内科7人、外科7人、妇产科6人）
- **时间范围**：2024年1月1日 至 2024年6月30日（共182天）
- **排班记录**：3640条（20人 × 182天）

## 数据特征

### 不公平因素

为模拟真实场景中的排班不公平现象，示例数据中设置了以下不公平因素：

1. **夜班分配不均**：N003、N004（内科）、N010、N011（外科）、N016、N017（妇产科）承担更多夜班
2. **投诉分布**：高夜班护士的投诉明显更多
3. **离职记录**：3条离职记录（退休1人、调岗1人、辞职1人）

### 节假日

数据中包含以下节假日的排班（按中国法定节假日简化）：

- 元旦（1月1日）
- 春节（2月1日-2月7日）
- 清明节（4月4日-4月6日）
- 劳动节（5月1日-5月3日）
- 国庆节（10月1日-10月7日，仅数据时间范围内无此期间）

## 使用方法

使用示例数据运行分析：

```bash
cd nurse-scheduling-fairness-index
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --attrition data/sample_attrition.csv --output output/sample_run
```

## 重新生成数据

如需重新生成示例数据，运行：

```bash
cd data
python generate_sample_data.py
```