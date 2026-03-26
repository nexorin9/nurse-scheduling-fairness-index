# Nurse Scheduling Fairness Index System

A quantitative model for measuring nurse scheduling fairness based on historical scheduling data and complaint/resignation records. Input scheduling CSV files to receive fairness scores, temporal trends, burnout risk warnings, and optimization suggestions.

## Features

### Core Analysis
- **Fairness Score (0-100)**: Calculates individual/department fairness scores based on working hours, shifts, holidays, consecutive work days, and other dimensions
- **In-Group Fairness Comparison**: Groups nurses by seniority/title, calculates individual deviation from group average
- **Temporal Trend Analysis**: Tracks monthly/quarterly fairness changes, automatically detects trend breakpoints
- **Burnout Risk Warning**: Identifies high-risk nurses and departments based on working hours, complaint rates, and attrition rates
- **Optimization Suggestions**: Generates data-driven scheduling optimization recommendations

### Visualizations
- **Temporal Trend Chart**: Line chart showing fairness changes over time, supports multi-department comparison
- **Radar Chart**: Displays individual/department performance across dimensions including working hours, shifts, holidays, and consecutive work
- **Heatmap**: Shows department x monthly fairness distribution, quickly identifies anomalies
- **Scatter Plot**: Displays non-linear relationship between working hours and fairness, marks high-risk areas

### CLI Features
- Individual nurse detailed report
- Department filtered analysis
- Multi-format export (JSON/CSV/Markdown)
- Quiet/detailed mode

## Tech Stack

- **Python CLI**: argparse command-line parsing
- **Statistical Analysis**: pandas, numpy, scipy
- **Visualization**: ECharts + Jinja2 templates
- **Testing**: pytest + pytest-cov

## Installation

```bash
# Clone the project
cd nurse-scheduling-fairness-index

# Install dependencies
pip install -r requirements.txt
```

## Command-Line Arguments

### Required Arguments

| Argument | Description |
|----------|-------------|
| `--scheduling <path>` | Path to scheduling CSV file (required) |

### Optional Data Arguments

| Argument | Description | Default |
|----------|-------------|---------|
| `--complaints <path>` | Path to complaints CSV file | None (optional) |
| `--attrition <path>` | Path to attrition records CSV file | None (optional) |
| `--output <path>` | Output directory path | `./output` |

### Filter Arguments

| Argument | Description |
|----------|-------------|
| `--nurse-id <id>` | Filter specific nurse ID, generate individual detailed report |
| `--department <name>` | Filter specific department, supports multiple departments separated by comma, e.g., `Internal Medicine,Surgery` |

### Output Format Arguments

| Argument | Description | Available Values | Default |
|----------|-------------|------------------|---------|
| `--format <type>` | Output report format | `json`, `csv`, `markdown` | `json` |

### Other Arguments

| Argument | Description |
|----------|-------------|
| `--quiet` | Quiet mode, reduces console output |
| `--verbose` | Detailed output mode, shows more processing information |
| `--version` | Show version information |
| `--help` | Show help information |

## Usage Examples

### Basic Analysis (Full Data)

```bash
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --attrition data/sample_attrition.csv --output output/full_analysis
```

**Output:**
```
╔══════════════════════════════════════════════════════════════════╗
║           Nurse Scheduling Fairness Index System v1.0.0           ║
╚══════════════════════════════════════════════════════════════════╝
[1/6] Loading scheduling data: data/sample_scheduling.csv
[2/6] Loading complaints data: data/sample_complaints.csv
[3/6] Loading attrition data: data/sample_attrition.csv
[4/6] Data summary: 3640 scheduling records, 20 nurses, 3 departments
         Date range: 2024-01-01 ~ 2024-06-30
         Complaint records: 20
         Attrition records: 3
[5/6] Running analysis engine...
[6/6] Generating HTML visualization report...
         HTML report: output/full_analysis/fairness_dashboard.html

Analysis complete!
Output directory: output/full_analysis
```

### Individual Nurse Detailed Report

```bash
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --nurse-id N003 --output output/nurse_n003
```

**Sample Output:**
```
==================================================
Nurse N003 Fairness Score: 58.3 / 100
==================================================

Issue Summary:
- Night shift count significantly higher than group average (12 vs group average 8)
- Longest consecutive night shift streak reaches 5 days
- Fairness ranking: 18th out of 20 nurses
```

### Department Filtered Analysis

```bash
python -m src.main --scheduling data/sample_scheduling.csv --department Internal Medicine --output output/internal_medicine
```

### Multi-Department Comparison Analysis

```bash
python -m src.main --scheduling data/sample_scheduling.csv --department Internal Medicine,Surgery --output output/dept_comparison
```

### Export CSV Format

```bash
python -m src.main --scheduling data/sample_scheduling.csv --format csv --output output/csv_export
```

### Quiet Mode (Reduced Output)

```bash
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --quiet --output output/quiet_run
```

## Input Data Format

### Scheduling CSV (sample_scheduling.csv)

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| nurse_id | String | Nurse employee ID | N001 |
| department | String | Department name | Internal Medicine |
| shift_type | String | Shift type: day/night/middle/rest/leave | day |
| date | Date | Date in YYYY-MM-DD format | 2024-01-01 |
| weekday | Integer | Day of week (0=Monday, 6=Sunday) | 0 |

**Example:**
```csv
nurse_id,department,shift_type,date,weekday
N001,Internal Medicine,day,2024-01-01,0
N001,Internal Medicine,night,2024-01-02,1
N002,Surgery,day,2024-01-01,0
```

### Complaints CSV (sample_complaints.csv)

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| nurse_id | String | Nurse employee ID | N003 |
| complaint_type | String | Complaint type | Excessive night shifts |
| date | Date | Complaint date | 2024-02-15 |
| description | String | Detailed complaint description | Worked 12 consecutive night shifts in February |

**Complaint Type Enumeration:** Unfair scheduling / Overtime not compensated / Excessive consecutive night shifts / Holiday not taken / Staff shortage / Other

**Example:**
```csv
nurse_id,complaint_type,date,description
N003,Excessive night shifts,2024-02-15,Worked 12 consecutive night shifts in February,身体吃不消
N007,Unfair scheduling,2024-03-20,Other nurses in the same department have significantly fewer night shifts
```

### Attrition Records CSV (sample_attrition.csv)

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| nurse_id | String | Nurse employee ID | N014 |
| attrition_type | String | Attrition type | Resignation |
| date | Date | Attrition date | 2024-06-01 |

**Attrition Type Enumeration:** Resignation / Transfer / Retirement

**Example:**
```csv
nurse_id,attrition_type,date
N014,Resignation,2024-06-01
N015,Transfer,2024-05-15
N016,Retirement,2024-04-30
```

## Output Files

### Directory Structure

```
output/<run_name>/
├── fairness_report.json          # Fairness analysis report (JSON)
├── fairness_dashboard.html       # Visualization dashboard (HTML)
├── burnout_warnings.json        # Burnout risk warnings (JSON)
├── full_analysis_result.json    # Complete analysis results (JSON)
├── fairness_scores.csv           # Fairness scores (CSV format, only with --format csv)
├── burnout_scores.csv            # Burnout risk scores (CSV format, only with --format csv)
├── fairness_report.md            # Markdown report (only with --format markdown)
└── nurse_<id>_report.html       # Individual nurse report (only with --nurse-id)
    nurse_<id>_report.json        # Individual nurse JSON report (only with --nurse-id)
```

### fairness_report.json Structure

```json
{
  "summary": {
    "total_nurses": 20,
    "total_records": 3640,
    "date_range": "2024-01-01 ~ 2024-06-30",
    "departments": ["Internal Medicine", "Surgery", "Obstetrics & Gynecology"]
  },
  "fairness_scores": [
    {
      "nurse_id": "N001",
      "department": "Internal Medicine",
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
    {"department": "Internal Medicine", "avg_fairness": 78.5, "rank": 1},
    {"department": "Surgery", "avg_fairness": 72.3, "rank": 2},
    {"department": "Obstetrics & Gynecology", "avg_fairness": 68.1, "rank": 3}
  ],
  "trends": {
    "monthly_fairness": [...]
  },
  "suggestions": [
    {"nurse_id": "N003", "issue": "Excessive night shifts", "suggestion": "Recommend reducing night shift frequency"}
  ]
}
```

### burnout_warnings.json Structure

```json
{
  "high_risk_nurses": [
    {
      "nurse_id": "N003",
      "department": "Internal Medicine",
      "burnout_score": 82.5,
      "risk_factors": ["Excessive night shifts", "Excessive consecutive work days", "Has complaint records"],
      "recommendations": ["Appropriately reduce night shifts", "Arrange consecutive rest"]
    }
  ],
  "high_risk_departments": [
    {
      "department": "Internal Medicine",
      "avg_burnout_score": 65.3,
      "high_risk_count": 3
    }
  ]
}
```

### fairness_dashboard.html Preview

The visualization dashboard includes the following charts:

1. **Top Summary**: Total nurses, departments, average fairness score, risk warnings count
2. **Temporal Trend Chart**: Monthly fairness trend line chart by department
3. **Heatmap**: Department x monthly fairness distribution (color gradient from red=low to green=high)
4. **Radar Chart**: Multi-dimensional performance of selected nurse/department
5. **Scatter Plot**: Working hours vs fairness, marks high-risk areas
6. **Department Ranking**: Bar chart showing average fairness by department
7. **Risk Warning List**: High burnout risk nurse list

## Sample Data

The project includes simulated sample data in the `data/` directory:

- **3 departments**: Internal Medicine, Surgery, Obstetrics & Gynecology
- **20 nurses**: 7 in Internal Medicine, 7 in Surgery, 6 in Obstetrics & Gynecology
- **6 months of data**: January - June 2024
- **Pre-set unfairness factors**: Some nurses with excessive night shifts, existing complaint and attrition records

Run full example:
```bash
python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --attrition data/sample_attrition.csv --output output/demo
```

## Project Structure

```
nurse-scheduling-fairness-index/
├── src/
│   ├── main.py                 # CLI entry point
│   ├── engine.py               # Core analysis engine
│   ├── data_models.py          # Data model definitions
│   ├── features/
│   │   ├── workload.py        # Workload statistical features
│   │   ├── fairness.py        # Fairness calculation
│   │   ├── trends.py          # Trend analysis
│   │   └── burnout.py         # Burnout warning
│   └── visualizations/
│       ├── trend_chart.py      # Temporal trend chart
│       ├── radar_chart.py      # Radar chart
│       ├── heatmap_chart.py    # Heatmap
│       ├── scatter_chart.py    # Scatter plot
│       ├── report_generator.py # Comprehensive report generation
│       └── individual_report.py # Individual nurse report
├── data/
│   ├── sample_scheduling.csv   # Sample scheduling data
│   ├── sample_complaints.csv   # Sample complaints data
│   ├── sample_attrition.csv    # Sample attrition data
│   └── README.md               # Data description
├── templates/                   # Jinja2 templates
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Testing

```bash
# Run all tests
pytest

# Run tests with coverage report
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_fairness.py -v
```

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
