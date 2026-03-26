"""
可视化模块 - 公平感热力图

使用 ECharts 生成排班公平感热力图，展示各科室 × 月度的公平感分布，快速发现异常。
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd


def render_fairness_heatmap(
    heatmap_data: List[Dict],
    output_path: Optional[str] = None,
    title: str = "排班公平感热力图",
    height: str = "500px",
    width: str = "100%",
) -> str:
    """生成公平感热力图 ECharts HTML

    Args:
        heatmap_data: 热力图数据列表，每项包含 department, year_month, fairness_score, nurse_count
        output_path: 可选，输出 HTML 文件路径
        title: 图表标题
        height: 图表高度
        width: 图表宽度

    Returns:
        HTML 字符串

    Example:
        >>> heatmap_data = [
        ...     {"department": "内科", "year_month": "2024-01", "fairness_score": 95.5, "nurse_count": 5},
        ...     {"department": "内科", "year_month": "2024-02", "fairness_score": 88.2, "nurse_count": 5},
        ...     {"department": "外科", "year_month": "2024-01", "fairness_score": 92.0, "nurse_count": 4},
        ... ]
        >>> html = render_fairness_heatmap(heatmap_data, title="科室×月度公平感分布")
    """
    if not heatmap_data:
        return _render_empty_chart(title, height, width)

    df = pd.DataFrame(heatmap_data)

    # 获取所有科室（x轴）和月份（y轴）
    departments = sorted(df["department"].unique())
    months = sorted(df["year_month"].unique())

    # 构建热力图数据矩阵
    data = []
    for dept in departments:
        for idx, month in enumerate(months):
            match = df[(df["department"] == dept) & (df["year_month"] == month)]
            if not match.empty:
                score = round(float(match["fairness_score"].values[0]), 1)
                nurse_count = int(match["nurse_count"].values[0]) if "nurse_count" in match.columns else 0
            else:
                score = None
                nurse_count = 0
            data.append([departments.index(dept), idx, score, nurse_count, dept, month])

    context = {
        "title": title,
        "departments": json.dumps(departments, ensure_ascii=False),
        "months": json.dumps(months, ensure_ascii=False),
        "data": json.dumps(data, ensure_ascii=False),
        "height": height,
        "width": width,
    }

    html = _HEATMAP_TEMPLATE.format(**context)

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
        "departments": json.dumps([], ensure_ascii=False),
        "months": json.dumps([], ensure_ascii=False),
        "data": json.dumps([], ensure_ascii=False),
        "height": height,
        "width": width,
    }
    return _HEATMAP_TEMPLATE.format(**context)


def save_heatmap_to_file(
    heatmap_data: List[Dict],
    file_path: str,
    title: str = "排班公平感热力图",
    **kwargs
) -> str:
    """保存公平感热力图到文件

    Args:
        heatmap_data: 热力图数据
        file_path: 输出文件路径
        title: 图表标题
        **kwargs: 其他传递给 render_fairness_heatmap 的参数

    Returns:
        保存的文件路径
    """
    html = render_fairness_heatmap(
        heatmap_data=heatmap_data,
        title=title,
        **kwargs
    )
    output_file = Path(file_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    return str(output_file)


def build_heatmap_data_from_trends(
    trend_data: List[Dict]
) -> List[Dict]:
    """从趋势数据构建热力图数据

    Args:
        trend_data: 趋势数据列表，每项包含 year_month, group_name, avg_fairness_score, nurse_count

    Returns:
        热力图数据列表
    """
    heatmap_data = []
    for item in trend_data:
        heatmap_data.append({
            "department": item.get("group_name", "未知科室"),
            "year_month": item.get("year_month", ""),
            "fairness_score": item.get("avg_fairness_score", 0),
            "nurse_count": item.get("nurse_count", 0)
        })
    return heatmap_data


# ECharts 热力图 HTML 模板
_HEATMAP_TEMPLATE = '''<!DOCTYPE html>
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
        .color-scale {{
            display: flex;
            align-items: center;
            justify-content: flex-end;
            margin-top: 12px;
            gap: 8px;
            font-size: 12px;
            color: #666;
        }}
        .color-scale-bar {{
            width: 200px;
            height: 12px;
            border-radius: 2px;
            background: linear-gradient(to right, #e6f7ff, #1890ff, #52c41a, #fadb14, #f5222d);
        }}
        .scale-labels {{
            display: flex;
            justify-content: space-between;
            width: 200px;
            font-size: 10px;
            color: #999;
        }}
    </style>
</head>
<body>
    <div class="chart-container">
        <div class="chart-title">{title}</div>
        <div id="chart"></div>
        <div class="color-scale">
            <span>低公平感</span>
            <div class="color-scale-bar"></div>
            <span>高公平感</span>
        </div>
        <div class="chart-footer">生成时间: <span id="generated-time"></span></div>
    </div>

    <script>
        // 获取 DOM 元素
        var chartDom = document.getElementById('chart');
        var myChart = echarts.init(chartDom);

        // 配置数据
        var departments = {departments};
        var months = {months};
        var rawData = {data};

        // 设置生成时间
        document.getElementById('generated-time').textContent = new Date().toLocaleString('zh-CN');

        // 处理数据：提取热力图数值
        var heatmapData = rawData.map(function(item) {{
            return [item[0], item[1], item[2] !== null ? item[2] : '-'];
        }});

        // 标注异常值（公平感低于60或高于95）
        var markData = rawData.filter(function(item) {{
            return item[2] !== null && (item[2] < 60 || item[2] > 95);
        }}).map(function(item) {{
            return {{
                coord: [item[0], item[1]],
                value: item[2],
                dept: item[4],
                month: item[5]
            }};
        }});

        // 指定图表的配置项和数据
        var option = {{
            tooltip: {{
                position: 'top',
                backgroundColor: 'rgba(50, 50, 50, 0.9)',
                borderColor: '#333',
                borderWidth: 1,
                padding: [10, 15],
                textStyle: {{
                    color: '#fff'
                }},
                formatter: function(params) {{
                    if (!params.value || params.value[2] === '-') {{
                        return '<div style="font-weight:bold;margin-bottom:5px;">无数据</div>';
                    }}
                    var dept = departments[params.value[0]];
                    var month = months[params.value[1]];
                    var score = params.value[2];
                    var nurseCount = params.value[3];
                    var status = score < 60 ? '⚠️ 偏低' : (score > 95 ? '⭐ 偏高' : '正常');
                    return '<div style="font-weight:bold;margin-bottom:8px;">' + dept + ' - ' + month + '</div>' +
                           '<div>公平感评分: <span style="color:' + (score < 60 ? '#f5222d' : (score > 95 ? '#52c41a' : '#fff')) + ';font-weight:bold;">' + score.toFixed(1) + '</span></div>' +
                           '<div>护士人数: ' + nurseCount + '人</div>' +
                           '<div style="margin-top:4px;">' + status + '</div>';
                }}
            }},
            grid: {{
                left: '2%',
                right: '8%',
                bottom: '15%',
                top: '10%',
                containLabel: true
            }},
            xAxis: {{
                type: 'category',
                data: departments,
                splitArea: {{
                    show: true
                }},
                axisLine: {{
                    lineStyle: {{
                        color: '#ddd'
                    }}
                }},
                axisLabel: {{
                    color: '#666',
                    fontSize: 12,
                    rotate: 30
                }},
                name: '科室',
                nameLocation: 'middle',
                nameGap: 50,
                nameTextStyle: {{
                    color: '#666',
                    fontSize: 13
                }}
            }},
            yAxis: {{
                type: 'category',
                data: months,
                splitArea: {{
                    show: true
                }},
                axisLine: {{
                    lineStyle: {{
                        color: '#ddd'
                    }}
                }},
                axisLabel: {{
                    color: '#666',
                    fontSize: 12
                }},
                name: '月份',
                nameLocation: 'middle',
                nameGap: 40,
                nameTextStyle: {{
                    color: '#666',
                    fontSize: 13
                }}
            }},
            visualMap: {{
                min: 40,
                max: 100,
                calculable: true,
                orient: 'vertical',
                right: '2%',
                top: 'center',
                itemWidth: 15,
                itemHeight: 200,
                textStyle: {{
                    color: '#666',
                    fontSize: 12
                }},
                inRange: {{
                    color: ['#f5222d', '#fa541c', '#faad14', '#52c41a', '#1890ff', '#e6f7ff']
                }},
                formatter: function(value) {{
                    return value.toFixed(0) + '分';
                }}
            }},
            series: [{{
                name: '公平感评分',
                type: 'heatmap',
                data: heatmapData,
                label: {{
                    show: true,
                    color: '#333',
                    fontSize: 11,
                    formatter: function(params) {{
                        if (params.value[2] === '-') return '';
                        return params.value[2].toFixed(0);
                    }}
                }},
                emphasis: {{
                    itemStyle: {{
                        shadowBlur: 10,
                        shadowColor: 'rgba(0, 0, 0, 0.5)',
                        borderWidth: 2,
                        borderColor: '#333'
                    }}
                }},
                itemStyle: {{
                    borderWidth: 1,
                    borderColor: '#fff'
                }}
            }}]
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
