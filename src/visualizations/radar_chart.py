"""
可视化模块 - 公平感雷达图

使用 ECharts 生成排班公平感多维度雷达图，支持个人视角和科室视角切换，
展示各维度（工时、班次、节假日、连续工作等）上的表现。
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd


def render_fairness_radar_chart(
    radar_data: Union[Dict[str, Any], List[Dict]],
    output_path: Optional[str] = None,
    title: str = "排班公平感雷达图",
    view_mode: str = "person",  # "person" or "department"
    height: str = "600px",
    width: str = "100%",
) -> str:
    """生成公平感雷达图 ECharts HTML

    Args:
        radar_data: 雷达图数据，支持两种格式:
            - 个人视角: Dict[nurse_id, Dict with keys: total_hours, day_shifts, night_shifts,
                         holiday_shifts, consecutive_days, fairness_score]
            - 科室视角: List[Dict with keys: department, total_hours, day_shifts, night_shifts,
                            holiday_shifts, consecutive_days, fairness_score]
        output_path: 可选，输出 HTML 文件路径
        title: 图表标题
        view_mode: 视角模式，"person" 个人视角 或 "department" 科室视角
        height: 图表高度
        width: 图表宽度

    Returns:
        HTML 字符串

    Example (个人视角):
        >>> data = {
        ...     "N001": {"total_hours": 180, "day_shifts": 15, "night_shifts": 8,
        ...              "holiday_shifts": 2, "consecutive_days": 5, "fairness_score": 85.5},
        ... }
        >>> html = render_fairness_radar_chart(data, title="N001 公平感雷达图", view_mode="person")

    Example (科室视角):
        >>> data = [
        ...     {"department": "内科", "total_hours": 180, "day_shifts": 15, "night_shifts": 8,
        ...      "holiday_shifts": 2, "consecutive_days": 5, "fairness_score": 85.5},
        ... ]
        >>> html = render_fairness_radar_chart(data, title="科室公平感雷达图", view_mode="department")
    """
    if not radar_data:
        return _render_empty_chart(title, height, width)

    # 处理两种数据格式
    if view_mode == "person":
        processed_data = _process_person_data(radar_data)
    else:
        processed_data = _process_department_data(radar_data)

    if not processed_data["series"]:
        return _render_empty_chart(title, height, width)

    context = {
        "title": title,
        "view_mode": view_mode,
        "indicators": json.dumps(processed_data["indicators"], ensure_ascii=False),
        "series": json.dumps(processed_data["series"], ensure_ascii=False),
        "legend_data": json.dumps(processed_data["legend_data"], ensure_ascii=False),
        "height": height,
        "width": width,
    }

    html = _RADAR_CHART_TEMPLATE.format(**context)

    # 如果指定了输出路径，保存文件
    if output_path:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html)

    return html


def _process_person_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """处理个人视角数据

    Args:
        data: Dict[nurse_id, Dict with metrics]

    Returns:
        处理后的数据结构
    """
    # 雷达图指标定义（5个维度 + 公平感评分作为参考）
    indicators = [
        {"name": "总工时", "max": 300, "unit": "小时"},
        {"name": "白班次数", "max": 30, "unit": "次"},
        {"name": "夜班次数", "max": 20, "unit": "次"},
        {"name": "节假日值班", "max": 10, "unit": "次"},
        {"name": "连续工作", "max": 10, "unit": "天"},
        {"name": "公平感评分", "max": 100, "unit": "分"},
    ]

    series = []
    legend_data = []
    colors = [
        "#5470c6", "#91cc75", "#fac858", "#ee6666",
        "#73c0de", "#3ba272", "#fc8452", "#9a60b4",
        "#ea7ccc", "#48b8d0", "#f7ba1e", "#b5b5b5"
    ]

    for idx, (nurse_id, metrics) in enumerate(data.items()):
        # 归一化数值到 0-100 范围
        values = [
            _normalize_value(metrics.get("total_hours", 0), 0, 300),
            _normalize_value(metrics.get("day_shifts", 0), 0, 30),
            _normalize_value(metrics.get("night_shifts", 0), 0, 20),
            _normalize_value(metrics.get("holiday_shifts", 0), 0, 10),
            _normalize_value(metrics.get("consecutive_days", 0), 0, 10),
            _normalize_value(metrics.get("fairness_score", 0), 0, 100),
        ]

        series.append({
            "name": nurse_id,
            "type": "radar",
            "data": [{
                "value": values,
                "name": nurse_id,
                "itemStyle": {
                    "color": colors[idx % len(colors)]
                },
                "areaStyle": {
                    "color": f"rgba({_hex_to_rgb(colors[idx % len(colors)])} 0.3)"
                },
                "lineStyle": {
                    "color": colors[idx % len(colors)],
                    "width": 2
                },
                "emphasis": {
                    "lineStyle": {
                        "width": 3
                    },
                    "areaStyle": {
                        "color": f"rgba({_hex_to_rgb(colors[idx % len(colors)])} 0.5)"
                    }
                }
            }]
        })
        legend_data.append(nurse_id)

    return {
        "indicators": indicators,
        "series": series,
        "legend_data": legend_data
    }


def _process_department_data(data: List[Dict]) -> Dict[str, Any]:
    """处理科室视角数据

    Args:
        data: List[Dict with department metrics]

    Returns:
        处理后的数据结构
    """
    # 雷达图指标定义
    indicators = [
        {"name": "总工时", "max": 3000, "unit": "小时"},
        {"name": "白班次数", "max": 300, "unit": "次"},
        {"name": "夜班次数", "max": 200, "unit": "次"},
        {"name": "节假日值班", "max": 50, "unit": "次"},
        {"name": "连续工作", "max": 50, "unit": "天"},
        {"name": "公平感评分", "max": 100, "unit": "分"},
    ]

    series = []
    legend_data = []
    colors = [
        "#5470c6", "#91cc75", "#fac858", "#ee6666",
        "#73c0de", "#3ba272", "#fc8452", "#9a60b4",
        "#ea7ccc", "#48b8d0", "#f7ba1e", "#b5b5b5"
    ]

    for idx, dept_data in enumerate(data):
        dept_name = dept_data.get("department", f"科室{idx+1}")

        # 归一化数值到 0-100 范围
        values = [
            _normalize_value(dept_data.get("total_hours", 0), 0, 3000),
            _normalize_value(dept_data.get("day_shifts", 0), 0, 300),
            _normalize_value(dept_data.get("night_shifts", 0), 0, 200),
            _normalize_value(dept_data.get("holiday_shifts", 0), 0, 50),
            _normalize_value(dept_data.get("consecutive_days", 0), 0, 50),
            _normalize_value(dept_data.get("fairness_score", 0), 0, 100),
        ]

        series.append({
            "name": dept_name,
            "type": "radar",
            "data": [{
                "value": values,
                "name": dept_name,
                "itemStyle": {
                    "color": colors[idx % len(colors)]
                },
                "areaStyle": {
                    "color": f"rgba({_hex_to_rgb(colors[idx % len(colors)])} 0.3)"
                },
                "lineStyle": {
                    "color": colors[idx % len(colors)],
                    "width": 2
                },
                "emphasis": {
                    "lineStyle": {
                        "width": 3
                    },
                    "areaStyle": {
                        "color": f"rgba({_hex_to_rgb(colors[idx % len(colors)])} 0.5)"
                    }
                }
            }]
        })
        legend_data.append(dept_name)

    return {
        "indicators": indicators,
        "series": series,
        "legend_data": legend_data
    }


def _normalize_value(value: Union[int, float], min_val: float, max_val: float) -> float:
    """将数值归一化到 0-100 范围

    Args:
        value: 原始数值
        min_val: 最小值
        max_val: 最大值

    Returns:
        归一化后的数值（0-100）
    """
    if max_val == min_val:
        return 50.0
    normalized = (value - min_val) / (max_val - min_val) * 100
    return round(max(0, min(100, normalized)), 1)


def _hex_to_rgb(hex_color: str) -> str:
    """将十六进制颜色转换为 RGB 字符串

    Args:
        hex_color: 十六进制颜色值，如 '#5470c6'

    Returns:
        RGB 字符串，如 '84, 112, 198'
    """
    hex_color = hex_color.lstrip('#')
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return f"{r}, {g}, {b}"


def _render_empty_chart(title: str, height: str, width: str) -> str:
    """渲染空数据图表"""
    indicators = [
        {"name": "总工时", "max": 100, "unit": "小时"},
        {"name": "白班次数", "max": 30, "unit": "次"},
        {"name": "夜班次数", "max": 20, "unit": "次"},
        {"name": "节假日值班", "max": 10, "unit": "次"},
        {"name": "连续工作", "max": 10, "unit": "天"},
        {"name": "公平感评分", "max": 100, "unit": "分"},
    ]
    context = {
        "title": title,
        "view_mode": "person",
        "indicators": json.dumps(indicators, ensure_ascii=False),
        "series": json.dumps([], ensure_ascii=False),
        "legend_data": json.dumps([], ensure_ascii=False),
        "height": height,
        "width": width,
    }
    return _RADAR_CHART_TEMPLATE.format(**context)


def save_radar_chart_to_file(
    radar_data: Union[Dict[str, Any], List[Dict]],
    file_path: str,
    title: str = "排班公平感雷达图",
    view_mode: str = "person",
    **kwargs
) -> str:
    """保存公平感雷达图到文件

    Args:
        radar_data: 雷达图数据
        file_path: 输出文件路径
        title: 图表标题
        view_mode: 视角模式
        **kwargs: 其他传递给 render_fairness_radar_chart 的参数

    Returns:
        保存的文件路径
    """
    html = render_fairness_radar_chart(
        radar_data=radar_data,
        title=title,
        view_mode=view_mode,
        **kwargs
    )
    output_file = Path(file_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    return str(output_file)


def build_radar_data_from_analysis(
    scheduling_records: List,
    fairness_df: pd.DataFrame,
    workload_df: pd.DataFrame,
    holiday_df: pd.DataFrame,
    consecutive_df: pd.DataFrame,
    group_mapping: Dict[str, List[str]],
    view_mode: str = "person"
) -> Union[Dict[str, Any], List[Dict]]:
    """从分析结果构建雷达图数据

    Args:
        scheduling_records: 排班记录列表
        fairness_df: 公平感评分 DataFrame
        workload_df: 工时统计 DataFrame
        holiday_df: 节假日值班统计 DataFrame
        consecutive_df: 连续工作天数统计 DataFrame
        group_mapping: 科室到护士的映射
        view_mode: 视角模式，"person" 或 "department"

    Returns:
        雷达图数据
    """
    if view_mode == "person":
        # 个人视角
        result = {}
        for _, row in fairness_df.iterrows():
            nurse_id = row["nurse_id"]

            # 获取工时数据
            workload_row = workload_df[workload_df["nurse_id"] == nurse_id]
            total_hours = float(workload_row["total_hours"].values[0]) if not workload_row.empty else 0

            # 获取班次类型统计
            from ..features.workload import get_shift_type_counts_per_nurse
            shift_counts = get_shift_type_counts_per_nurse(scheduling_records)
            shift_row = shift_counts[shift_counts["nurse_id"] == nurse_id]
            day_shifts = int(shift_row["白班"].values[0]) if not shift_row.empty else 0
            night_shifts = int(shift_row["夜班"].values[0]) if not shift_row.empty else 0

            # 获取节假日值班
            holiday_row = holiday_df[holiday_df["nurse_id"] == nurse_id]
            holiday_shifts = int(holiday_row["holiday_shifts"].values[0]) if not holiday_row.empty else 0

            # 获取连续工作天数
            consecutive_row = consecutive_df[consecutive_df["nurse_id"] == nurse_id]
            consecutive_days = int(consecutive_row["max_consecutive_days"].values[0]) if not consecutive_row.empty else 0

            result[nurse_id] = {
                "total_hours": total_hours,
                "day_shifts": day_shifts,
                "night_shifts": night_shifts,
                "holiday_shifts": holiday_shifts,
                "consecutive_days": consecutive_days,
                "fairness_score": float(row["fairness_score"])
            }
        return result
    else:
        # 科室视角
        result = []
        for dept_name, nurse_ids in group_mapping.items():
            dept_fairness = fairness_df[fairness_df["nurse_id"].isin(nurse_ids)]

            if dept_fairness.empty:
                continue

            # 汇总工时
            dept_workload = workload_df[workload_df["nurse_id"].isin(nurse_ids)]
            total_hours = float(dept_workload["total_hours"].sum()) if not dept_workload.empty else 0

            # 汇总班次
            shift_counts = get_shift_type_counts_per_nurse(scheduling_records)
            dept_shifts = shift_counts[shift_counts["nurse_id"].isin(nurse_ids)]
            day_shifts = int(dept_shifts["白班"].sum()) if not dept_shifts.empty else 0
            night_shifts = int(dept_shifts["夜班"].sum()) if not dept_shifts.empty else 0

            # 汇总节假日
            dept_holidays = holiday_df[holiday_df["nurse_id"].isin(nurse_ids)]
            holiday_shifts = int(dept_holidays["holiday_shifts"].sum()) if not dept_holidays.empty else 0

            # 汇总连续工作天数
            dept_consecutive = consecutive_df[consecutive_df["nurse_id"].isin(nurse_ids)]
            consecutive_days = int(dept_consecutive["max_consecutive_days"].max()) if not dept_consecutive.empty else 0

            # 平均公平感评分
            avg_fairness = float(dept_fairness["fairness_score"].mean())

            result.append({
                "department": dept_name,
                "total_hours": total_hours,
                "day_shifts": day_shifts,
                "night_shifts": night_shifts,
                "holiday_shifts": holiday_shifts,
                "consecutive_days": consecutive_days,
                "fairness_score": avg_fairness
            })
        return result


# ECharts 雷达图 HTML 模板
_RADAR_CHART_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background-color: #f5f7fa;
            padding: 20px;
        }}
        .chart-container {{
            background: white;
            border-radius: 12px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
            padding: 24px;
            margin-bottom: 20px;
        }}
        .chart-title {{
            font-size: 20px;
            font-weight: 600;
            color: #333;
            margin-bottom: 20px;
            padding-bottom: 12px;
            border-bottom: 2px solid #eef1f5;
        }}
        .view-mode-badge {{
            display: inline-block;
            padding: 4px 12px;
            background-color: #e6f7ff;
            color: #1890ff;
            border-radius: 4px;
            font-size: 12px;
            margin-left: 12px;
            vertical-align: middle;
        }}
        #chart {{
            width: {width};
            height: {height};
        }}
        .chart-footer {{
            margin-top: 16px;
            padding-top: 12px;
            border-top: 1px solid #eef1f5;
            font-size: 12px;
            color: #999;
            text-align: right;
        }}
        .legend-note {{
            color: #666;
            font-size: 12px;
            margin-top: 8px;
        }}
        .indicator-legend {{
            display: flex;
            flex-wrap: wrap;
            gap: 16px;
            margin-top: 16px;
            padding: 12px;
            background-color: #fafafa;
            border-radius: 8px;
        }}
        .indicator-item {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 12px;
            color: #666;
        }}
        .indicator-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: #5470c6;
        }}
    </style>
</head>
<body>
    <div class="chart-container">
        <div class="chart-title">
            {title}
            <span class="view-mode-badge">{view_mode}</span>
        </div>
        <div id="chart"></div>
        <div class="indicator-legend">
            <div class="indicator-item"><span class="indicator-dot" style="background-color: #5470c6;"></span>总工时</div>
            <div class="indicator-item"><span class="indicator-dot" style="background-color: #91cc75;"></span>白班次数</div>
            <div class="indicator-item"><span class="indicator-dot" style="background-color: #fac858;"></span>夜班次数</div>
            <div class="indicator-item"><span class="indicator-dot" style="background-color: #ee6666;"></span>节假日值班</div>
            <div class="indicator-item"><span class="indicator-dot" style="background-color: #73c0de;"></span>连续工作</div>
            <div class="indicator-item"><span class="indicator-dot" style="background-color: #3ba272;"></span>公平感评分</div>
        </div>
        <div class="chart-footer">生成时间: <span id="generated-time"></span></div>
    </div>

    <script>
        // 获取 DOM 元素
        var chartDom = document.getElementById('chart');
        var myChart = echarts.init(chartDom);

        // 配置数据
        var indicators = {indicators};
        var series = {series};
        var legendData = {legend_data};

        // 设置生成时间
        document.getElementById('generated-time').textContent = new Date().toLocaleString('zh-CN');

        // 构建 indicator 数组
        var radarIndicator = indicators.map(function(ind) {{
            return {{
                name: ind.name + (ind.unit ? ' (' + ind.unit + ')' : ''),
                max: ind.max
            }};
        }});

        // 指定图表的配置项和数据
        var option = {{
            tooltip: {{
                trigger: 'item',
                backgroundColor: 'rgba(50, 50, 50, 0.9)',
                borderColor: '#333',
                borderWidth: 1,
                padding: [10, 15],
                textStyle: {{
                    color: '#fff'
                }},
                formatter: function(params) {{
                    if (!params.data || !params.data.value) return '';
                    var result = '<div style="font-weight:bold;margin-bottom:8px;">' + params.name + '</div>';
                    var names = ['总工时', '白班次数', '夜班次数', '节假日值班', '连续工作', '公平感评分'];
                    params.data.value.forEach(function(val, idx) {{
                        if (val !== null && val !== undefined) {{
                            result += names[idx] + ': ' + val.toFixed(1) + '<br/>';
                        }}
                    }});
                    return result;
                }}
            }},
            legend: {{
                data: legendData,
                show: legendData.length > 1,
                bottom: 10,
                textStyle: {{
                    color: '#666',
                    fontSize: 12
                }},
                itemWidth: 20,
                itemHeight: 12,
                itemGap: 16
            }},
            radar: {{
                indicator: radarIndicator,
                center: ['50%', '55%'],
                radius: '65%',
                startAngle: 90,
                shape: 'polygon',
                splitNumber: 5,
                axisName: {{
                    color: '#666',
                    fontSize: 12,
                    padding: [3, 8]
                }},
                splitLine: {{
                    lineStyle: {{
                        color: '#e0e0e0',
                        type: 'dashed'
                    }}
                }},
                splitArea: {{
                    show: true,
                    areaStyle: {{
                        color: ['#fafafa', '#f0f0f0', '#e8e8e8', '#e0e0e0', '#d8d8d8'].reverse()
                    }}
                }},
                axisLine: {{
                    lineStyle: {{
                        color: '#d0d0d0'
                    }}
                }}
            }},
            series: series,
            color: [
                '#5470c6', '#91cc75', '#fac858', '#ee6666',
                '#73c0de', '#3ba272', '#fc8452', '#9a60b4',
                '#ea7ccc', '#48b8d0', '#f7ba1e', '#b5b5b5'
            ]
        }};

        // 使用刚指定的配置项和数据显示图表
        myChart.setOption(option);

        // 响应窗口大小变化
        window.addEventListener('resize', function() {{
            myChart.resize();
        }});
    </script>
</body>
</html>'''


# 导入 List 类型提示需要的 typing
from typing import List