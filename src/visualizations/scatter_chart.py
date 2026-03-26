"""
可视化模块 - 工时与公平感散点图

使用 ECharts 生成个人工时 vs 公平感评分散点图，发现工时与公平感的非线性关系，
并标注高风险区域（高工时+低公平感）。
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd


def render_workload_vs_fairness_scatter(
    scatter_data: List[Dict],
    output_path: Optional[str] = None,
    title: str = "个人工时 vs 公平感评分",
    height: str = "550px",
    width: str = "100%",
) -> str:
    """生成工时 vs 公平感散点图 ECharts HTML

    Args:
        scatter_data: 散点图数据列表，每项包含:
            - nurse_id: 护士ID
            - department: 科室
            - total_hours: 总工时
            - fairness_score: 公平感评分
            - deviation_ratio: 偏离比例（可选）
            - shift_night_count: 夜班次数（可选）
            - shift_holiday_count: 节假日值班次数（可选）
        output_path: 可选，输出 HTML 文件路径
        title: 图表标题
        height: 图表高度
        width: 图表宽度

    Returns:
        HTML 字符串

    Example:
        >>> scatter_data = [
        ...     {"nurse_id": "N001", "department": "内科", "total_hours": 1200, "fairness_score": 95.5},
        ...     {"nurse_id": "N002", "department": "内科", "total_hours": 1500, "fairness_score": 62.3},
        ... ]
        >>> html = render_workload_vs_fairness_scatter(scatter_data, title="工时与公平感关系")
    """
    if not scatter_data:
        return _render_empty_chart(title, height, width)

    df = pd.DataFrame(scatter_data)

    # 准备散点数据
    scatter_points = []
    for _, row in df.iterrows():
        scatter_points.append({
            "name": row.get("nurse_id", ""),
            "department": row.get("department", "未知科室"),
            "value": [
                round(float(row["total_hours"]), 1),
                round(float(row["fairness_score"]), 1)
            ],
            "nurse_id": row.get("nurse_id", ""),
            "deviation_ratio": round(float(row.get("deviation_ratio", 0)), 2),
            "shift_night_count": int(row.get("shift_night_count", 0)),
            "shift_holiday_count": int(row.get("shift_holiday_count", 0)),
            "shift_total": int(row.get("shift_total", 0)),
        })

    # 计算高风险区域边界
    # 高工时阈值：取总工时上四分位数
    all_hours = [p["value"][0] for p in scatter_points]
    all_hours_sorted = sorted(all_hours)
    q1_idx = len(all_hours_sorted) // 4
    high_workload_threshold = all_hours_sorted[q1_idx * 3] if q1_idx > 0 else all_hours_sorted[-1]
    # 低公平感阈值：60分（倦怠风险线）
    low_fairness_threshold = 60.0

    # 按科室分组数据
    departments = sorted(df["department"].unique())
    department_colors = {
        dept: _get_department_color(idx)
        for idx, dept in enumerate(departments)
    }

    # 构建分组 series 数据
    series_data = []
    for dept in departments:
        dept_points = [p for p in scatter_points if p["department"] == dept]
        series_data.append({
            "name": dept,
            "type": "scatter",
            "data": [p["value"] for p in dept_points],
            # 附加信息用于 tooltip
            "extra_data": [(p["nurse_id"], p["deviation_ratio"], p["shift_night_count"], p["shift_holiday_count"]) for p in dept_points],
            "symbolSize": 14,
            "itemStyle": {
                "color": department_colors[dept],
                "opacity": 0.8
            },
            "emphasis": {
                "focus": "self",
                "itemStyle": {
                    "shadowBlur": 15,
                    "shadowColor": "rgba(0, 0, 0, 0.4)",
                    "borderWidth": 2,
                    "borderColor": "#fff"
                }
            }
        })

    # 标注高风险区域（矩形）
    risk_zone_data = [
        {
            "xaxis": high_workload_threshold,
            "yaxis": low_fairness_threshold,
            "width": max(all_hours) - high_workload_threshold + 50,
            "height": low_fairness_threshold
        }
    ]

    context = {
        "title": title,
        "series": json.dumps(series_data, ensure_ascii=False),
        "departments": json.dumps(departments, ensure_ascii=False),
        "department_colors": json.dumps(department_colors, ensure_ascii=False),
        "all_hours": json.dumps(all_hours, ensure_ascii=False),
        "high_workload_threshold": round(high_workload_threshold, 1),
        "low_fairness_threshold": low_fairness_threshold,
        "height": height,
        "width": width,
        "min_hours": round(min(all_hours) - 20, 0) if all_hours else 0,
        "max_hours": round(max(all_hours) + 20, 0) if all_hours else 100,
    }

    html = _SCATTER_CHART_TEMPLATE.format(**context)

    if output_path:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html)

    return html


def _render_empty_chart(title: str, height: str, width: str) -> str:
    """渲染空数据图表"""
    context = {
        "title": title,
        "series": json.dumps([], ensure_ascii=False),
        "departments": json.dumps([], ensure_ascii=False),
        "department_colors": json.dumps({}, ensure_ascii=False),
        "all_hours": json.dumps([], ensure_ascii=False),
        "high_workload_threshold": 0,
        "low_fairness_threshold": 60,
        "height": height,
        "width": width,
        "min_hours": 0,
        "max_hours": 100,
    }
    return _SCATTER_CHART_TEMPLATE.format(**context)


def save_scatter_to_file(
    scatter_data: List[Dict],
    file_path: str,
    title: str = "个人工时 vs 公平感评分",
    **kwargs
) -> str:
    """保存散点图到文件

    Args:
        scatter_data: 散点图数据
        file_path: 输出文件路径
        title: 图表标题
        **kwargs: 其他传递给 render_workload_vs_fairness_scatter 的参数

    Returns:
        保存的文件路径
    """
    html = render_workload_vs_fairness_scatter(
        scatter_data=scatter_data,
        title=title,
        **kwargs
    )
    output_file = Path(file_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    return str(output_file)


def build_scatter_data_from_fairness(
    fairness_df: pd.DataFrame,
    workload_df: pd.DataFrame,
    shift_counts_df: Optional[pd.DataFrame] = None
) -> List[Dict]:
    """从公平感和工时数据构建散点图数据

    Args:
        fairness_df: 公平感评分 DataFrame，列: nurse_id, group_name, personal_hours, fairness_score, deviation_ratio
        workload_df: 工时统计 DataFrame，列: nurse_id, total_hours
        shift_counts_df: 班次次数统计 DataFrame，列: nurse_id, 夜班, 节假日值班（可选）

    Returns:
        散点图数据列表
    """
    # 合并公平感和工时数据
    if fairness_df.empty or workload_df.empty:
        return []

    # 基于 fairness_df 构建基本数据
    result = []
    for _, row in fairness_df.iterrows():
        nurse_id = row["nurse_id"]
        dept = row.get("group_name", "未知科室")

        # 获取总工时
        workload_match = workload_df[workload_df["nurse_id"] == nurse_id]
        total_hours = float(workload_match["total_hours"].values[0]) if not workload_match.empty else row.get("personal_hours", 0)

        item = {
            "nurse_id": nurse_id,
            "department": dept,
            "total_hours": round(total_hours, 1),
            "fairness_score": round(float(row["fairness_score"]), 1),
            "deviation_ratio": round(float(row.get("deviation_ratio", 0)), 2),
        }

        # 如果有班次统计，添加夜班和节假日信息
        if shift_counts_df is not None and not shift_counts_df.empty:
            shift_match = shift_counts_df[shift_counts_df["nurse_id"] == nurse_id]
            if not shift_match.empty:
                item["shift_night_count"] = int(shift_match.get("夜班", shift_match.get("night", 0)).values[0])
                item["shift_holiday_count"] = int(shift_match.get("holiday_shifts", 0).values[0])

        result.append(item)

    return result


def _get_department_color(idx: int) -> str:
    """获取科室对应的颜色"""
    colors = [
        "#5470c6", "#91cc75", "#fac858", "#ee6666",
        "#73c0de", "#3ba272", "#fc8452", "#9a60b4",
        "#ea7ccc", "#48b8d0", "#f7ba1e", "#b5b5b5"
    ]
    return colors[idx % len(colors)]


# ECharts 散点图 HTML 模板
_SCATTER_CHART_TEMPLATE = '''<!DOCTYPE html>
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
        .risk-zone-legend {{
            display: flex;
            align-items: center;
            margin-top: 12px;
            gap: 20px;
            font-size: 12px;
            color: #666;
        }}
        .risk-zone-item {{
            display: flex;
            align-items: center;
            gap: 6px;
        }}
        .risk-zone-box {{
            width: 16px;
            height: 16px;
            border-radius: 2px;
        }}
        .risk-zone-high {{
            background-color: rgba(245, 34, 45, 0.15);
            border: 2px dashed #f5222d;
        }}
    </style>
</head>
<body>
    <div class="chart-container">
        <div class="chart-title">{title}</div>
        <div id="chart"></div>
        <div class="risk-zone-legend">
            <div class="risk-zone-item">
                <div class="risk-zone-box risk-zone-high"></div>
                <span>高风险区域（高工时 + 低公平感）</span>
            </div>
            <div class="legend-note">气泡大小表示夜班/节假日值班次数（越大越多）</div>
        </div>
        <div class="chart-footer">生成时间: <span id="generated-time"></span></div>
    </div>

    <script>
        // 获取 DOM 元素
        var chartDom = document.getElementById('chart');
        var myChart = echarts.init(chartDom);

        // 配置数据
        var series = {series};
        var departments = {departments};
        var departmentColors = {department_colors};
        var allHours = {all_hours};
        var highWorkloadThreshold = {high_workload_threshold};
        var lowFairnessThreshold = {low_fairness_threshold};
        var minHours = {min_hours};
        var maxHours = {max_hours};

        // 设置生成时间
        document.getElementById('generated-time').textContent = new Date().toLocaleString('zh-CN');

        // 高风险区域矩形
        var riskZone = {{
            x: highWorkloadThreshold,
            y: 0,
            width: maxHours - highWorkloadThreshold + 50,
            height: lowFairnessThreshold,
            shape: {{
                x: highWorkloadThreshold,
                y: 0,
                width: maxHours - highWorkloadThreshold + 50,
                height: lowFairnessThreshold
            }},
            style: {{
                fill: 'rgba(245, 34, 45, 0.08)',
                stroke: '#f5222d',
                lineWidth: 1.5,
                lineDash: [4, 4],
                opacity: 1
            }},
            silent: true
        }};

        // 构建 series
        var chartSeries = [
            {{
                name: '高风险区域',
                type: 'custom',
                renderItem: function (params, api) {{
                    return {{
                        type: 'rect',
                        shape: riskZone.shape,
                        style: riskZone.style
                    }};
                }},
                data: [0],
                z: 0
            }}
        ];

        // 添加科室散点数据
        series.forEach(function(serie) {{
            chartSeries.push({{
                name: serie.name,
                type: 'scatter',
                data: serie.data,
                symbolSize: function(data) {{
                    // 根据偏离比例调整点大小
                    var deviation = Math.abs(serie.extra_data && serie.extra_data[serie.data.indexOf(data)]
                        ? serie.extra_data[serie.data.indexOf(data)][1] : 0);
                    var baseSize = 12;
                    var size = baseSize + Math.min(Math.abs(deviation) / 5, 8);
                    return size;
                }},
                itemStyle: {{
                    color: departmentColors[serie.name] || '#5470c6',
                    opacity: 0.8
                }},
                emphasis: {{
                    focus: 'self',
                    itemStyle: {{
                        shadowBlur: 15,
                        shadowColor: 'rgba(0, 0, 0, 0.4)',
                        borderWidth: 2,
                        borderColor: '#fff'
                    }}
                }}
            }});
        }});

        // 指定图表的配置项和数据
        var option = {{
            tooltip: {{
                trigger: 'item',
                backgroundColor: 'rgba(50, 50, 50, 0.95)',
                borderColor: '#333',
                borderWidth: 1,
                padding: [12, 16],
                textStyle: {{
                    color: '#fff'
                }},
                formatter: function(params) {{
                    if (params.seriesName === '高风险区域') return '';
                    var data = params.value;
                    var nurseId = params.data[2] || params.dataIndex;
                    var extra = series[params.seriesIndex - 1];
                    var extraData = extra && extra.extra_data ? extra.extra_data[params.dataIndex] : null;

                    var deviation = extraData ? extraData[1] : 0;
                    var nightCount = extraData ? extraData[2] : 0;
                    var holidayCount = extraData ? extraData[3] : 0;

                    var riskClass = data[1] < lowFairnessThreshold && data[0] > highWorkloadThreshold ? '⚠️' : '';
                    var riskText = data[1] < lowFairnessThreshold && data[0] > highWorkloadThreshold
                        ? '<div style="color:#f5222d;font-weight:bold;margin-top:6px;">高风险！需关注</div>' : '';

                    return '<div style="font-weight:bold;margin-bottom:8px;">' + params.seriesName + ' - ' + params.name + '</div>' +
                           '<div>工时: <span style="color:#fac858;font-weight:bold;">' + data[0].toFixed(1) + '</span> 小时</div>' +
                           '<div>公平感评分: <span style="color:' + (data[1] < 60 ? '#f5222d' : '#52c41a') + ';font-weight:bold;">' + data[1].toFixed(1) + '</span></div>' +
                           '<div style="margin-top:6px;">偏离均值: ' + (deviation >= 0 ? '+' : '') + deviation.toFixed(1) + '%</div>' +
                           '<div>夜班次数: ' + nightCount + ' | 节假日值班: ' + holidayCount + '</div>' +
                           riskText;
                }}
            }},
            legend: {{
                data: departments,
                right: '5%',
                top: '10px',
                textStyle: {{
                    color: '#666',
                    fontSize: 12
                }},
                itemWidth: 14,
                itemHeight: 14,
                itemGap: 12
            }},
            grid: {{
                left: '3%',
                right: '8%',
                bottom: '10%',
                top: '15%',
                containLabel: true
            }},
            xAxis: {{
                type: 'value',
                name: '总工时（小时）',
                nameLocation: 'middle',
                nameGap: 35,
                nameTextStyle: {{
                    color: '#666',
                    fontSize: 13
                }},
                min: minHours,
                max: maxHours,
                axisLine: {{
                    lineStyle: {{
                        color: '#ddd'
                    }}
                }},
                axisTick: {{
                    alignWithLabel: true
                }},
                axisLabel: {{
                    color: '#666',
                    fontSize: 12
                }},
                splitLine: {{
                    lineStyle: {{
                        color: '#eef1f5',
                        type: 'dashed'
                    }}
                }}
            }},
            yAxis: {{
                type: 'value',
                name: '公平感评分',
                nameLocation: 'middle',
                nameGap: 45,
                nameTextStyle: {{
                    color: '#666',
                    fontSize: 13
                }},
                min: 0,
                max: 100,
                axisLine: {{
                    show: false
                }},
                axisTick: {{
                    show: false
                }},
                axisLabel: {{
                    color: '#666',
                    fontSize: 12,
                    formatter: '{{value}}'
                }},
                splitLine: {{
                    lineStyle: {{
                        color: '#eef1f5',
                        type: 'dashed'
                    }}
                }},
                markLine: {{
                    silent: true,
                    symbol: 'none',
                    lineStyle: {{
                        color: '#f5222d',
                        type: 'solid',
                        width: 1.5,
                        opacity: 0.6
                    }},
                    data: [{{
                        yAxis: lowFairnessThreshold,
                        label: {{
                            formatter: '倦怠风险线（' + lowFairnessThreshold + '分）',
                            position: 'end',
                            color: '#f5222d',
                            fontSize: 11
                        }}
                    }}]
                }},
                markArea: {{
                    silent: true,
                    data: [[
                        {{
                            yAxis: 0,
                            itemStyle: {{
                                color: 'rgba(245, 34, 45, 0.05)'
                            }}
                        }},
                        {{
                            yAxis: lowFairnessThreshold
                        }}
                    ]]
                }}
            }},
            series: chartSeries,
            color: [
                '#5470c6', '#91cc75', '#fac858', '#ee6666',
                '#73c0de', '#3ba272', '#fc8452', '#9a60b4'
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
