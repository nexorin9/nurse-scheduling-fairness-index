# 护理排班公平感指数系统

基于历史排班数据和投诉/离职记录，构建护士排班公平感量化模型，输入排班CSV即可输出公平感评分、时序趋势、倦怠风险预警和优化建议。

## 功能特性

### 核心分析
- **公平感评分（0-100）**：基于工时、班次、节假日、连续工作等多维度计算个人/科室公平感评分
- **组内公平性对比**：按工龄/职称分组，计算个人相对组均值的偏离度
- **时序趋势分析**：追踪月度/季度公平感变化，自动检测趋势突变点
- **倦怠风险预警**：综合工时、投诉率、离职率识别高风险护士和科室
- **优化建议生成**：基于数据驱动生成排班优化建议清单

### 可视化图表
- **时序趋势图**：展示公平感随时间变化的折线图，支持多科室对比
- **雷达图**：展示个人/科室在工时、班次、节假日、连续工作等维度的表现
- **热力图**：展示科室×月度的公平感分布，快速发现异常
- **散点图**：展示工时与公平感的非线性关系，标注高风险区域

### CLI 功能
- 单护士详细报告
- 科室筛选分析
- 多格式导出（JSON/CSV/Markdown）
- 安静模式/详细模式

## 技术栈

- **Python CLI**：argparse 命令行解析
- **统计分析**：pandas、numpy、scipy
- **可视化**：ECharts + Jinja2 模板
- **测试**：pytest + pytest-cov

## 安装

```bash
# 克隆项目
cd nurse-scheduling-fairness-index

# 安装依赖
pip install -r requirements.txt
```

## 命令行参数

### 必需参数

| 参数 | 说明 |
|------|------|
| `--scheduling <path>` | 排班CSV文件路径（必需） |

### 可选数据参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--complaints <path>` | 投诉CSV文件路径 | 无（可选） |
| `--attrition <path>` | 离职记录CSV文件路径 | 无（可选） |
| `--output <path>` | 输出目录路径 | `./output` |

### 筛选参数

| 参数 | 说明 |
|------|------|
| `--nurse-id <id>` | 筛选特定护士ID，生成个人详细报告 |
| `--department <name>` | 筛选特定科室，支持多科室用逗号分隔，如 `内科,外科` |

### 输出格式参数

| 参数 | 说明 | 可选值 | 默认值 |
|------|------|--------|--------|
| `--format <type>` | 输出报告格式 | `json`, `csv`, `markdown` | `json` |

### 其他参数

| 参数 | 说明 |
|------|------|
| `--quiet` | 安静模式，减少控制台输出 |
| `--verbose` | 详细输出模式，显示更多处理信息 |
| `--version` | 显示版本信息 |
| `--help` | 显示帮助信息 |

## 使用示例

### 基础分析（全量数据）

```bash
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --attrition data/sample_attrition.csv --output output/full_analysis
```

**输出：**
```
╔══════════════════════════════════════════════════════════════════╗
║           护理排班公平感指数系统 v1.0.0                          ║
║           Nurse Scheduling Fairness Index System                ║
╚══════════════════════════════════════════════════════════════════╝
[1/6] 加载排班数据: data/sample_scheduling.csv
[2/6] 加载投诉数据: data/sample_complaints.csv
[3/6] 加载离职数据: data/sample_attrition.csv
[4/6] 数据摘要: 3640 条排班记录, 20 名护士, 3 个科室
         日期范围: 2024-01-01 ~ 2024-06-30
         投诉记录: 20 条
         离职记录: 3 条
[5/6] 运行分析引擎...
[6/6] 生成HTML可视化报告...
         HTML报告: output/full_analysis/fairness_dashboard.html

分析完成！
输出目录: output/full_analysis
```

### 单护士详细报告

```bash
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --nurse-id N003 --output output/nurse_n003
```

**输出示例：**
```
==================================================
护士 N003 公平感评分: 58.3 / 100
==================================================

问题摘要:
- 夜班次数显著高于组内均值（12次 vs 组均8次）
- 连续夜班天数最长达到5天
- 公平感排名: 20名护士中第18名
```

### 科室筛选分析

```bash
python -m src.main --scheduling data/sample_scheduling.csv --department 内科 --output output/internal_medicine
```

### 多科室对比分析

```bash
python -m src.main --scheduling data/sample_scheduling.csv --department 内科,外科 --output output/dept_comparison
```

### 导出CSV格式

```bash
python -m src.main --scheduling data/sample_scheduling.csv --format csv --output output/csv_export
```

### 安静模式（减少输出）

```bash
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --quiet --output output/quiet_run
```

## 输入数据格式

### 排班 CSV (sample_scheduling.csv)

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| nurse_id | 字符串 | 护士工号 | N001 |
| department | 字符串 | 科室名称 | 内科 |
| shift_type | 字符串 | 班次类型：白班/夜班/中班/休息/班休 | 白班 |
| date | 日期 | 日期，格式 YYYY-MM-DD | 2024-01-01 |
| weekday | 整数 | 星期几（0=周一，6=周日） | 0 |

**示例：**
```csv
nurse_id,department,shift_type,date,weekday
N001,内科,白班,2024-01-01,0
N001,内科,夜班,2024-01-02,1
N002,外科,白班,2024-01-01,0
```

### 投诉 CSV (sample_complaints.csv)

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| nurse_id | 字符串 | 护士工号 | N003 |
| complaint_type | 字符串 | 投诉类型 | 连续夜班过多 |
| date | 日期 | 投诉日期 | 2024-02-15 |
| description | 字符串 | 投诉详细描述 | 2月份连续值了12个夜班 |

**投诉类型枚举：** 排班不公平 / 加班未补贴 / 连续夜班过多 / 节假日未休 / 人手不足 / 其他

**示例：**
```csv
nurse_id,complaint_type,date,description
N003,连续夜班过多,2024-02-15,2月份连续值了12个夜班，身体吃不消
N007,排班不公平,2024-03-20,同科室其他护士夜班明显少于我
```

### 离职记录 CSV (sample_attrition.csv)

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| nurse_id | 字符串 | 护士工号 | N014 |
| attrition_type | 字符串 | 离职类型 | 辞职 |
| date | 日期 | 离职日期 | 2024-06-01 |

**离职类型枚举：** 辞职 / 调岗 / 退休

**示例：**
```csv
nurse_id,attrition_type,date
N014,辞职,2024-06-01
N015,调岗,2024-05-15
N016,退休,2024-04-30
```

## 输出文件

### 目录结构

```
output/<run_name>/
├── fairness_report.json          # 公平感分析报告（JSON）
├── fairness_dashboard.html       # 可视化仪表板（HTML）
├── burnout_warnings.json        # 倦怠风险预警（JSON）
├── full_analysis_result.json    # 完整分析结果（JSON）
├── fairness_scores.csv           # 公平感评分（CSV格式，仅--format csv时）
├── burnout_scores.csv            # 倦怠风险评分（CSV格式，仅--format csv时）
├── fairness_report.md            # Markdown报告（仅--format markdown时）
└── nurse_<id>_report.html       # 单护士报告（仅--nurse-id时）
    nurse_<id>_report.json        # 单护士JSON报告（仅--nurse-id时）
```

### fairness_report.json 结构

```json
{
  "summary": {
    "total_nurses": 20,
    "total_records": 3640,
    "date_range": "2024-01-01 ~ 2024-06-30",
    "departments": ["内科", "外科", "妇产科"]
  },
  "fairness_scores": [
    {
      "nurse_id": "N001",
      "department": "内科",
      "fairness_score": 85.2,
      "total_hours": 720.5,
      "night_shifts": 8,
      "holiday_shifts": 3,
      "consecutive_workdays_max": 4,
      "group_deviation": -2.3,
      "rank": 1
    }
  ],
  "department_ranking": [
    {"department": "内科", "avg_fairness": 78.5, "rank": 1},
    {"department": "外科", "avg_fairness": 72.3, "rank": 2},
    {"department": "妇产科", "avg_fairness": 68.1, "rank": 3}
  ],
  "trends": {
    "monthly_fairness": [...]
  },
  "suggestions": [
    {"nurse_id": "N003", "issue": "夜班过多", "suggestion": "建议减少夜班频次"}
  ]
}
```

### burnout_warnings.json 结构

```json
{
  "high_risk_nurses": [
    {
      "nurse_id": "N003",
      "department": "内科",
      "burnout_score": 82.5,
      "risk_factors": ["夜班过多", "连续工作天数过长", "有投诉记录"],
      "recommendations": ["适当减少夜班", "安排连续休息"]
    }
  ],
  "high_risk_departments": [
    {
      "department": "内科",
      "avg_burnout_score": 65.3,
      "high_risk_count": 3
    }
  ]
}
```

### fairness_dashboard.html 预览

可视化仪表板包含以下图表：

1. **顶部摘要**：总护士数、科室数、平均公平感评分、风险预警数
2. **时序趋势图**：各科室公平感月度变化折线图
3. **热力图**：科室×月度的公平感分布（颜色从红=低到绿=高）
4. **雷达图**：选中护士/科室的多维度表现
5. **散点图**：工时 vs 公平感，标注高风险区域
6. **科室排名**：柱状图展示各科室平均公平感
7. **风险预警列表**：高倦怠风险护士清单

## 示例数据

项目包含模拟示例数据（`data/` 目录）：

- **3个科室**：内科、外科、妇产科
- **20名护士**：内科7人、外科7人、妇产科6人
- **6个月数据**：2024年1月-6月
- **预设不公平因素**：部分护士夜班偏多、存在投诉和离职记录

运行完整示例：
```bash
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --attrition data/sample_attrition.csv --output output/demo
```

## 项目结构

```
nurse-scheduling-fairness-index/
├── src/
│   ├── main.py                 # CLI入口
│   ├── engine.py               # 核心分析引擎
│   ├── data_models.py          # 数据模型定义
│   ├── features/
│   │   ├── workload.py        # 工时统计特征
│   │   ├── fairness.py        # 公平性计算
│   │   ├── trends.py          # 趋势分析
│   │   └── burnout.py         # 倦怠预警
│   └── visualizations/
│       ├── trend_chart.py      # 时序趋势图
│       ├── radar_chart.py      # 雷达图
│       ├── heatmap_chart.py    # 热力图
│       ├── scatter_chart.py    # 散点图
│       ├── report_generator.py # 综合报告生成
│       └── individual_report.py # 单护士报告
├── data/
│   ├── sample_scheduling.csv   # 示例排班数据
│   ├── sample_complaints.csv   # 示例投诉数据
│   ├── sample_attrition.csv    # 示例离职数据
│   └── README.md               # 数据说明
├── templates/                   # Jinja2模板
├── requirements.txt
├── pyproject.toml
└── README.md
```

## 测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=src --cov-report=html

# 运行特定测试文件
pytest tests/test_fairness.py -v
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
