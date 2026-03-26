"""
可视化模块 - 公平感时序趋势图

使用 ECharts 生成排班公平感月度/季度趋势折线图，支持多科室对比展示。
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd


def render_fairness_trend_chart(
    trend_data: List[Dict],
    output_path: Optional[str] = None,
    title: str = "排班公平感月度趋势",
    showlegend: bool = True,
    height: str = "500px",
    width: str = "100%",
) -> str:
    """生成公平感时序趋势 ECharts HTML

    Args:
        trend_data: 月度趋势数据列表，每项包含 year_month, group_name, avg_fairness_score, nurse_count
        output_path: 可选，输出 HTML 文件路径
        title: 图表标题
        showlegend: 是否显示图例
        height: 图表高度
        width: 图表宽度

    Returns:
        HTML 字符串

    Example:
        >>> trend_data = [
        ...     {"year_month": "2024-01", "group_name": "内科", "avg_fairness_score": 95.5, "nurse_count": 5},
        ...     {"year_month": "2024-02", "group_name": "内科", "avg_fairness_score": 88.2, "nurse_count": 5},
        ... ]
        >>> html = render_fairness_trend_chart(trend_data, title="内科公平感趋势")
    """
    if not trend_data:
        return _render_empty_chart(title, height, width)

    df = pd.DataFrame(trend_data)

    # 获取所有月份（排序）
    months = sorted(df["year_month"].unique())
    # 获取所有科室
    departments = df["group_name"].unique()

    # 准备 ECharts series 数据
    series = []
    # 使用颜色调色板
    colors = [
        "#5470c6", "#91cc75", "#fac858", "#ee6666",
        "#73c0de", "#3ba272", "#fc8452", "#9a60b4",
        "#ea7ccc", "#48b8d0", "#f7ba1e", "#b5b5b5"
    ]

    for idx, dept in enumerate(departments):
        dept_data = df[df["group_name"] == dept].sort_values("year_month")
        scores = []
        for m in months:
            match = dept_data[dept_data["year_month"] == m]
            if not match.empty:
                scores.append(round(float(match["avg_fairness_score"].values[0]), 1))
            else:
                scores.append(None)

        series.append({
            "name": dept,
            "type": "line",
            "data": scores,
            "smooth": True,
            "symbol": "circle",
            "symbolSize": 8,
            "lineStyle": {
                "width": 2,
                "color": colors[idx % len(colors)]
            },
            "itemStyle": {
                "color": colors[idx % len(colors)]
            },
            "emphasis": {
                "focus": "series",
                "itemStyle": {
                    "borderWidth": 2,
                    "borderColor": "#fff",
                    "shadowBlur": 10,
                    "shadowColor": "rgba(0, 0, 0, 0.3)"
                }
            }
        })

    # 计算整体平均趋势
    overall_scores = []
    for m in months:
        month_data = df[df["year_month"] == m]
        if not month_data.empty:
            overall_scores.append(round(float(month_data["avg_fairness_score"].mean()), 1))
        else:
            overall_scores.append(None)

    series.append({
        "name": "全院平均",
        "type": "line",
        "data": overall_scores,
        "smooth": True,
        "symbol": "diamond",
        "symbolSize": 10,
        "lineStyle": {
            "width": 3,
            "type": "dashed",
            "color": "#666666"
        },
        "itemStyle": {
            "color": "#666666"
        },
        "emphasis": {
            "focus": "series"
        }
    })

    context = {
        "title": title,
        "months": json.dumps(months, ensure_ascii=False),
        "series": json.dumps(series, ensure_ascii=False),
        "departments": json.dumps(list(departments) + ["全院平均"], ensure_ascii=False),
        "showlegend": showlegend,
        "showlegend_str": "true" if showlegend else "false",
        "height": height,
        "width": width,
        "grid_top": "80px" if showlegend else "40px",
    }

    html = _TREND_CHART_TEMPLATE.format(**context)

    # 如果指定了输出路径，保存文件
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
        "months": json.dumps([], ensure_ascii=False),
        "series": json.dumps([], ensure_ascii=False),
        "departments": json.dumps([], ensure_ascii=False),
        "showlegend": False,
        "showlegend_str": "false",
        "height": height,
        "width": width,
        "grid_top": "40px",
    }
    return _TREND_CHART_TEMPLATE.format(**context)


def save_trend_chart_to_file(
    trend_data: List[Dict],
    file_path: str,
    title: str = "排班公平感月度趋势",
    **kwargs
) -> str:
    """保存公平感趋势图到文件

    Args:
        trend_data: 月度趋势数据
        file_path: 输出文件路径
        title: 图表标题
        **kwargs: 其他传递给 render_fairness_trend_chart 的参数

    Returns:
        保存的文件路径
    """
    html = render_fairness_trend_chart(
        trend_data=trend_data,
        title=title,
        **kwargs
    )
    output_file = Path(file_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    return str(output_file)


# ECharts 趋势图 HTML 模板
_TREND_CHART_TEMPLATE = '''<!DOCTYPE html>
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
    </style>
</head>
<body>
    <div class="chart-container">
        <div class="chart-title">{title}</div>
        <div id="chart"></div>
        <div class="legend-note">虚线为全院平均值</div>
        <div class="chart-footer">生成时间: <span id="generated-time"></span></div>
    </div>

    <script>
        // 获取 DOM 元素
        var chartDom = document.getElementById('chart');
        var myChart = echarts.init(chartDom);

        // 配置数据
        var months = {months};
        var series = {series};
        var departments = {departments};

        // 设置生成时间
        document.getElementById('generated-time').textContent = new Date().toLocaleString('zh-CN');

        // 指定图表的配置项和数据
        var option = {{
            tooltip: {{
                trigger: 'axis',
                axisPointer: {{
                    type: 'cross',
                    label: {{
                        backgroundColor: '#6a7985'
                    }}
                }},
                formatter: function(params) {{
                    var result = params[0].axisValue + '<br/>';
                    params.forEach(function(item) {{
                        if (item.value !== null && item.value !== undefined) {{
                            var color = item.color;
                            if (typeof color === 'object') {{
                                color = item.color.colorStops ? item.color.colorStops[0].color : '#333';
                            }}
                            result += '<span style="display:inline-block;margin-right:5px;border-radius:10px;width:10px;height:10px;background-color:' + color + ';"></span>';
                            result += item.seriesName + ': ' + item.value.toFixed(1) + '<br/>';
                        }}
                    }});
                    return result;
                }}
            }},
            legend: {{
                data: departments,
                show: {showlegend_str},
                top: 10,
                textStyle: {{
                    color: '#666',
                    fontSize: 12
                }},
                itemWidth: 20,
                itemHeight: 12,
                itemGap: 16
            }},
            grid: {{
                left: '3%',
                right: '4%',
                bottom: '3%',
                top: {grid_top},
                containLabel: true
            }},
            xAxis: {{
                type: 'category',
                boundaryGap: false,
                data: months,
                axisLine: {{
                    lineStyle: {{
                        color: '#ddd'
                    }}
                }},
                axisLabel: {{
                    color: '#666',
                    fontSize: 12,
                    rotate: 0
                }},
                axisTick: {{
                    alignWithLabel: true
                }}
            }},
            yAxis: {{
                type: 'value',
                name: '公平感评分',
                nameTextStyle: {{
                    color: '#666',
                    fontSize: 12
                }},
                min: 0,
                max: 100,
                splitNumber: 5,
                axisLine: {{
                    show: false
                }},
                axisTick: {{
                    show: false
                }},
                axisLabel: {{
                    color: '#666',
                    fontSize: 12,
                    formatter: '{{' + 'value}}'
                }},
                splitLine: {{
                    lineStyle: {{
                        color: '#eef1f5',
                        type: 'dashed'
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
