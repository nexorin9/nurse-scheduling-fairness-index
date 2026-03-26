"""
可视化模块 - 单护士个人报告生成器

生成单护士的详细公平感分析 HTML 报告，包含：
- 个人公平感评分卡片
- 多维度雷达图
- 月度趋势图
- 工时分布
- 投诉历史
- 具体问题描述与改进建议
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


def generate_individual_html_report(
    nurse_report: Dict[str, Any],
    output_path: Optional[str] = None,
    project_name: str = "护理排班公平感指数系统",
) -> str:
    """生成单护士详细 HTML 报告

    Args:
        nurse_report: get_nurse_individual_report() 返回的单护士报告数据
        output_path: 可选，输出 HTML 文件路径
        project_name: 项目名称

    Returns:
        HTML 字符串
    """
    if nurse_report.get("error"):
        return f"<html><body><h1>错误</h1><p>{nurse_report['error']}</p></body></html>"

    nurse_id = nurse_report.get("nurse_id", "未知")
    department = nurse_report.get("department", "未知")
    workload = nurse_report.get("workload", {})
    fairness = nurse_report.get("fairness", {})
    burnout = nurse_report.get("burnout", {})
    monthly_trend = nurse_report.get("monthly_trend", [])
    complaints = nurse_report.get("complaints", [])

    # 公平感评分
    fairness_score = fairness.get("fairness_score", 0) if fairness else 0
    fairness_class = _get_score_class(fairness_score)

    # 倦怠风险
    burnout_score = burnout.get("burnout_risk_score", 0) if burnout else 0
    burnout_level = burnout.get("risk_level", "低风险") if burnout else "低风险"

    # 问题描述
    issues = _analyze_nurse_issues(workload, fairness, burnout)

    # 雷达图数据
    radar_data = _build_person_radar_data(nurse_report)

    # 趋势图数据
    trend_data = _build_trend_data(monthly_trend)

    # 组装 HTML
    html = _INDIVIDUAL_REPORT_TEMPLATE.format(
        project_name=project_name,
        nurse_id=nurse_id,
        department=department,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        record_count=nurse_report.get("record_count", 0),
        date_range_start=nurse_report.get("date_range", {}).get("start", "未知")[:7] if nurse_report.get("date_range", {}).get("start") else "未知",
        date_range_end=nurse_report.get("date_range", {}).get("end", "未知")[:7] if nurse_report.get("date_range", {}).get("end") else "未知",
        fairness_score=fairness_score,
        fairness_class=fairness_class,
        burnout_score=burnout_score,
        burnout_level=burnout_level,
        workload_json=json.dumps(workload, ensure_ascii=False),
        radar_data_json=json.dumps(radar_data, ensure_ascii=False),
        trend_data_json=json.dumps(trend_data, ensure_ascii=False),
        issues_html=_render_issues(issues),
        complaints_html=_render_complaints(complaints),
        workload_html=_render_workload(workload),
    )

    # 如果指定了输出路径，保存文件
    if output_path:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html)

    return html


def save_individual_report(
    nurse_report: Dict[str, Any],
    file_path: str,
    project_name: str = "护理排班公平感指数系统",
) -> str:
    """保存单护士 HTML 报告到文件

    Args:
        nurse_report: 单护士报告数据
        file_path: 输出文件路径
        project_name: 项目名称

    Returns:
        保存的文件路径
    """
    html = generate_individual_html_report(
        nurse_report=nurse_report,
        project_name=project_name,
    )
    output_file = Path(file_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    return str(output_file)


def _build_person_radar_data(nurse_report: Dict[str, Any]) -> Dict[str, Any]:
    """构建单护士雷达图数据"""
    workload = nurse_report.get("workload", {})
    fairness = nurse_report.get("fairness", {})
    shift_counts = workload.get("shift_counts", {})

    return {
        nurse_report.get("nurse_id", "N001"): {
            "total_hours": workload.get("total_hours", 0),
            "day_shifts": shift_counts.get("白班", 0) if isinstance(shift_counts, dict) else 0,
            "night_shifts": shift_counts.get("夜班", 0) if isinstance(shift_counts, dict) else 0,
            "holiday_shifts": workload.get("holiday_shifts", 0),
            "weekend_shifts": workload.get("weekend_shifts", 0),
            "consecutive_days": workload.get("max_consecutive_days", 0),
            "fairness_score": fairness.get("fairness_score", 0) if fairness else 0,
        }
    }


def _build_trend_data(monthly_trend: List[Dict]) -> List[Dict]:
    """构建月度趋势数据"""
    if not monthly_trend:
        return []
    # 转换数据格式以适应趋势图
    result = []
    for item in monthly_trend:
        result.append({
            "year_month": item.get("year_month", ""),
            "group_name": "个人",
            "avg_fairness_score": item.get("fairness_score", 0),
            "nurse_count": 1,
        })
    return result


def _analyze_nurse_issues(
    workload: Dict[str, Any],
    fairness: Dict[str, Any],
    burnout: Dict[str, Any],
) -> List[Dict[str, str]]:
    """分析护士的具体问题

    Returns:
        问题列表，每项包含 icon, title, description, priority
    """
    issues = []
    fairness_score = fairness.get("fairness_score", 100) if fairness else 100
    burnout_score = burnout.get("burnout_risk_score", 0) if burnout else 0

    # 公平感低
    if fairness_score < 60:
        issues.append({
            "icon": "⚠️",
            "title": "公平感评分过低",
            "description": f"个人公平感评分仅为 {fairness_score:.1f} 分，低于60分高风险阈值。需要关注排班分配的公平性。",
            "priority": "high",
        })
    elif fairness_score < 75:
        issues.append({
            "icon": "📊",
            "title": "公平感评分偏低",
            "description": f"个人公平感评分 {fairness_score:.1f} 分，有一定改进空间。",
            "priority": "medium",
        })

    # 工时过长
    weekly_avg = workload.get("weekly_avg_hours", 0)
    if weekly_avg > 50:
        issues.append({
            "icon": "⏰",
            "title": "周均工时过长",
            "description": f"周平均工时 {weekly_avg:.1f} 小时，超过50小时警戒线，存在过劳风险。",
            "priority": "high",
        })
    elif weekly_avg > 45:
        issues.append({
            "icon": "⏰",
            "title": "周均工时偏高",
            "description": f"周平均工时 {weekly_avg:.1f} 小时，建议关注工作生活平衡。",
            "priority": "medium",
        })

    # 连续工作天数过长
    max_consecutive = workload.get("max_consecutive_days", 0)
    if max_consecutive > 7:
        issues.append({
            "icon": "📅",
            "title": "连续值班过多",
            "description": f"最长连续值班 {max_consecutive} 天，超过7天建议安排休息。",
            "priority": "high",
        })
    elif max_consecutive > 5:
        issues.append({
            "icon": "📅",
            "title": "连续值班偏多",
            "description": f"最长连续值班 {max_consecutive} 天，建议关注疲劳累积。",
            "priority": "medium",
        })

    # 夜班过多
    shift_counts = workload.get("shift_counts", {})
    if isinstance(shift_counts, dict):
        night_shifts = int(shift_counts.get("夜班", 0))
        total_shifts = sum(
            int(v) for v in shift_counts.values()
            if isinstance(v, (int, float)) and v is not None
        )
        if total_shifts > 0 and night_shifts / total_shifts > 0.4:
            issues.append({
                "icon": "🌙",
                "title": "夜班比例偏高",
                "description": f"夜班占比 {night_shifts / total_shifts * 100:.1f}%，长期夜班可能影响健康。",
                "priority": "medium",
            })

    # 节假日值班
    holiday_shifts = workload.get("holiday_shifts", 0)
    if holiday_shifts > 4:
        issues.append({
            "icon": "🎉",
            "title": "节假日值班较多",
            "description": f"节假日值班 {holiday_shifts} 次，建议在排班时适当考虑补偿。",
            "priority": "low",
        })

    # 倦怠风险
    if burnout_score > 70:
        issues.append({
            "icon": "🔥",
            "title": "倦怠风险较高",
            "description": f"倦怠风险评分 {burnout_score:.1f}，建议关注工作状态，必要时调整排班或安排心理疏导。",
            "priority": "high",
        })

    if not issues:
        issues.append({
            "icon": "✅",
            "title": "状况良好",
            "description": "该护士各项指标正常，排班公平性良好。",
            "priority": "low",
        })

    return issues


def _render_issues(issues: List[Dict[str, str]]) -> str:
    """渲染问题列表 HTML"""
    items = []
    for issue in issues:
        priority_class = f"priority-{issue.get('priority', 'low')}"
        items.append(f'''
        <div class="issue-card {priority_class}">
            <div class="issue-icon">{issue.get("icon", "💡")}</div>
            <div class="issue-content">
                <div class="issue-title">{issue.get("title", "")}</div>
                <div class="issue-description">{issue.get("description", "")}</div>
            </div>
        </div>
        ''')
    return "".join(items)


def _render_complaints(complaints: List[Dict]) -> str:
    """渲染投诉历史 HTML"""
    if not complaints:
        return '<p class="empty-message">暂无投诉记录</p>'

    rows = []
    for c in complaints:
        rows.append(f'''
        <tr>
            <td>{c.get("date", "未知")}</td>
            <td><span class="complaint-type">{c.get("type", "其他")}</span></td>
            <td>{c.get("description", "-")}</td>
        </tr>
        ''')

    return f'''
    <table class="complaints-table">
        <thead>
            <tr><th>日期</th><th>类型</th><th>描述</th></tr>
        </thead>
        <tbody>{"".join(rows)}</tbody>
    </table>
    '''


def _render_workload(workload: Dict[str, Any]) -> str:
    """渲染工时统计 HTML"""
    if not workload:
        return '<p class="empty-message">暂无工时数据</p>'

    items = [
        ("总工时", f"{workload.get('total_hours', 0):.1f} 小时"),
        ("周均工时", f"{workload.get('weekly_avg_hours', 0):.1f} 小时"),
        ("最长连续工作", f"{workload.get('max_consecutive_days', 0)} 天"),
        ("节假日值班", f"{workload.get('holiday_shifts', 0)} 次"),
        ("周末值班", f"{workload.get('weekend_shifts', 0)} 次"),
    ]

    rows = []
    for label, value in items:
        rows.append(f'<div class="workload-item"><span class="workload-label">{label}</span><span class="workload-value">{value}</span></div>')

    return "".join(rows)


def _get_score_class(score: float) -> str:
    """根据评分返回 CSS 类名"""
    if score >= 90:
        return "score-high"
    elif score >= 75:
        return "score-medium"
    elif score >= 60:
        return "score-low"
    else:
        return "score-risk"


# 单护士 HTML 报告模板
_INDIVIDUAL_REPORT_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name} - 护士 {nurse_id} 个人报告</title>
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
            color: #333;
            line-height: 1.6;
        }}

        /* 导航栏 */
        .navbar {{
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 0 24px;
            height: 60px;
            display: flex;
            align-items: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            z-index: 1000;
        }}
        .navbar-brand {{
            color: white;
            font-size: 18px;
            font-weight: 600;
        }}
        .navbar-subtitle {{
            color: rgba(255,255,255,0.85);
            font-size: 14px;
            margin-left: 12px;
        }}

        /* 主容器 */
        .main-container {{
            max-width: 1100px;
            margin: 0 auto;
            padding: 80px 24px 48px;
        }}

        /* 报告头部 */
        .report-header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 16px;
            padding: 40px;
            margin-bottom: 24px;
            color: white;
            box-shadow: 0 8px 30px rgba(102, 126, 234, 0.3);
        }}
        .nurse-id {{
            font-size: 14px;
            opacity: 0.85;
            margin-bottom: 8px;
        }}
        .nurse-name {{
            font-size: 32px;
            font-weight: 700;
            margin-bottom: 4px;
        }}
        .nurse-dept {{
            font-size: 16px;
            opacity: 0.9;
        }}
        .header-meta {{
            display: flex;
            gap: 32px;
            margin-top: 20px;
            flex-wrap: wrap;
        }}
        .meta-item {{
            text-align: center;
        }}
        .meta-value {{
            font-size: 20px;
            font-weight: 600;
        }}
        .meta-label {{
            font-size: 12px;
            opacity: 0.8;
        }}

        /* 内容区块 */
        .section {{
            background: white;
            border-radius: 12px;
            padding: 24px 28px;
            margin-bottom: 20px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.06);
        }}
        .section-title {{
            font-size: 18px;
            font-weight: 600;
            color: #333;
            margin-bottom: 20px;
            padding-bottom: 12px;
            border-bottom: 2px solid #eef1f5;
        }}

        /* 评分卡片 */
        .score-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
        }}
        .score-card {{
            text-align: center;
            padding: 24px;
            border-radius: 12px;
            background: linear-gradient(135deg, #f8f9ff 0%, #f0f2ff 100%);
            border: 1px solid #e8ebfa;
        }}
        .score-card-value {{
            font-size: 48px;
            font-weight: 700;
            line-height: 1.2;
        }}
        .score-card-label {{
            font-size: 14px;
            color: #666;
            margin-top: 8px;
        }}
        .score-high {{ color: #52c41a; }}
        .score-medium {{ color: #faad14; }}
        .score-low {{ color: #fa8c16; }}
        .score-risk {{ color: #ff4d4f; }}

        /* 问题卡片 */
        .issues-container {{
            display: flex;
            flex-direction: column;
            gap: 12px;
        }}
        .issue-card {{
            display: flex;
            gap: 14px;
            padding: 16px 20px;
            border-radius: 10px;
            border-left: 4px solid;
        }}
        .issue-card.priority-high {{
            background: #fff7f7;
            border-color: #ff4d4f;
        }}
        .issue-card.priority-medium {{
            background: #fffbf0;
            border-color: #faad14;
        }}
        .issue-card.priority-low {{
            background: #f6ffed;
            border-color: #52c41a;
        }}
        .issue-icon {{
            font-size: 22px;
            width: 36px;
            height: 36px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        }}
        .issue-content {{
            flex: 1;
        }}
        .issue-title {{
            font-weight: 600;
            font-size: 15px;
            margin-bottom: 4px;
            color: #333;
        }}
        .issue-description {{
            font-size: 13px;
            color: #666;
            line-height: 1.5;
        }}

        /* 工时统计 */
        .workload-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 12px;
        }}
        .workload-item {{
            display: flex;
            justify-content: space-between;
            padding: 14px 16px;
            background: #f8f9fa;
            border-radius: 8px;
        }}
        .workload-label {{
            font-size: 13px;
            color: #666;
        }}
        .workload-value {{
            font-size: 14px;
            font-weight: 600;
            color: #333;
        }}

        /* 图表 */
        .chart-wrapper {{
            background: #fafbfc;
            border-radius: 10px;
            padding: 16px;
            border: 1px solid #eef1f5;
        }}
        .chart-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }}
        @media (max-width: 768px) {{
            .chart-grid {{
                grid-template-columns: 1fr;
            }}
        }}

        /* 投诉表格 */
        .complaints-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 14px;
        }}
        .complaints-table th {{
            background: #f8f9fa;
            padding: 12px 16px;
            text-align: left;
            font-weight: 600;
            color: #555;
            border-bottom: 2px solid #eef1f5;
        }}
        .complaints-table td {{
            padding: 12px 16px;
            border-bottom: 1px solid #f0f0f0;
        }}
        .complaint-type {{
            display: inline-block;
            padding: 3px 10px;
            background: #fff0f0;
            color: #ff4d4f;
            border-radius: 4px;
            font-size: 12px;
        }}

        /* 空数据 */
        .empty-message {{
            text-align: center;
            padding: 30px;
            color: #999;
            font-size: 14px;
        }}

        /* 页脚 */
        .footer {{
            text-align: center;
            padding: 24px;
            color: #999;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">{project_name}</div>
        <div class="navbar-subtitle">| 个人报告</div>
    </nav>

    <div class="main-container">
        <!-- 报告头部 -->
        <div class="report-header">
            <div class="nurse-id">护士ID</div>
            <div class="nurse-name">{nurse_id}</div>
            <div class="nurse-dept">{department}</div>
            <div class="header-meta">
                <div class="meta-item">
                    <div class="meta-value">{record_count}</div>
                    <div class="meta-label">排班记录</div>
                </div>
                <div class="meta-item">
                    <div class="meta-value">{date_range_start}</div>
                    <div class="meta-label">开始月份</div>
                </div>
                <div class="meta-item">
                    <div class="meta-value">{date_range_end}</div>
                    <div class="meta-label">结束月份</div>
                </div>
            </div>
        </div>

        <!-- 评分卡片 -->
        <div class="section">
            <h2 class="section-title">公平感评分</h2>
            <div class="score-cards">
                <div class="score-card">
                    <div class="score-card-value {fairness_class}">{fairness_score:.1f}</div>
                    <div class="score-card-label">公平感评分 (0-100)</div>
                </div>
                <div class="score-card">
                    <div class="score-card-value score-risk">{burnout_score:.1f}</div>
                    <div class="score-card-label">倦怠风险 (0-100)</div>
                </div>
                <div class="score-card">
                    <div class="score-card-value" style="font-size: 24px; color: #ff4d4f">{burnout_level}</div>
                    <div class="score-card-label">风险等级</div>
                </div>
            </div>
        </div>

        <!-- 问题分析 -->
        <div class="section">
            <h2 class="section-title">问题分析</h2>
            <div class="issues-container">
                {issues_html}
            </div>
        </div>

        <!-- 工时统计 -->
        <div class="section">
            <h2 class="section-title">工时统计</h2>
            <div class="workload-grid">
                {workload_html}
            </div>
        </div>

        <!-- 图表 -->
        <div class="section">
            <h2 class="section-title">数据分析</h2>
            <div class="chart-grid">
                <div class="chart-wrapper">
                    <div id="radar-chart" style="width: 100%; height: 350px;"></div>
                </div>
                <div class="chart-wrapper">
                    <div id="trend-chart" style="width: 100%; height: 350px;"></div>
                </div>
            </div>
        </div>

        <!-- 投诉历史 -->
        <div class="section">
            <h2 class="section-title">投诉历史</h2>
            {complaints_html}
        </div>

        <div class="footer">
            <p>报告生成时间: {generated_at}</p>
            <p>{project_name} v1.0</p>
        </div>
    </div>

    <script>
        // 雷达图
        (function() {{
            var radarData = {radar_data_json};
            var nurseId = '{nurse_id}';
            var data = radarData[nurseId] || {{}};

            var radarChart = echarts.init(document.getElementById('radar-chart'));
            var radarOption = {{
                title: {{
                    text: '多维度分析',
                    left: 'center',
                    textStyle: {{ fontSize: 14, fontWeight: 'normal', color: '#666' }}
                }},
                tooltip: {{
                    trigger: 'item',
                    backgroundColor: 'rgba(50, 50, 50, 0.9)',
                    borderColor: '#333',
                    textStyle: {{ color: '#fff' }}
                }},
                radar: {{
                    indicator: [
                        {{ name: '总工时', max: 300 }},
                        {{ name: '白班', max: 30 }},
                        {{ name: '夜班', max: 20 }},
                        {{ name: '节假日', max: 10 }},
                        {{ name: '连续工作', max: 10 }},
                        {{ name: '公平感', max: 100 }}
                    ],
                    center: ['50%', '55%'],
                    radius: '60%',
                    startAngle: 90,
                    shape: 'polygon',
                    splitNumber: 5,
                    axisName: {{ color: '#666', fontSize: 11 }},
                    splitLine: {{ lineStyle: {{ color: '#e0e0e0', type: 'dashed' }} }},
                    splitArea: {{ show: true, areaStyle: {{ color: ['#fafafa', '#f0f0f0', '#e8e8e8', '#e0e0e0', '#d8d8d8'].reverse() }} }},
                }},
                series: [{{
                    type: 'radar',
                    data: [{{
                        value: [
                            Math.min(data.total_hours || 0, 300),
                            data.day_shifts || 0,
                            data.night_shifts || 0,
                            data.holiday_shifts || 0,
                            data.consecutive_days || 0,
                            data.fairness_score || 0
                        ],
                        name: nurseId,
                        areaStyle: {{ color: 'rgba(102, 126, 234, 0.3)' }},
                        lineStyle: {{ color: '#667eea', width: 2 }},
                        itemStyle: {{ color: '#667eea' }}
                    }}]
                }}]
            }};
            radarChart.setOption(radarOption);
            window.addEventListener('resize', function() {{ radarChart.resize(); }});
        }})();

        // 趋势图
        (function() {{
            var trendData = {trend_data_json};
            var trendChart = echarts.init(document.getElementById('trend-chart'));

            if (!trendData || trendData.length === 0) {{
                document.getElementById('trend-chart').innerHTML = '<div class="empty-message">暂无趋势数据</div>';
                return;
            }}

            var months = trendData.map(function(d) {{ return d.year_month; }});
            var scores = trendData.map(function(d) {{ return d.avg_fairness_score || 0; }});

            var trendOption = {{
                title: {{
                    text: '月度公平感趋势',
                    left: 'center',
                    textStyle: {{ fontSize: 14, fontWeight: 'normal', color: '#666' }}
                }},
                tooltip: {{
                    trigger: 'axis',
                    axisPointer: {{ type: 'cross' }}
                }},
                grid: {{
                    left: '3%',
                    right: '4%',
                    bottom: '3%',
                    top: '60px',
                    containLabel: true
                }},
                xAxis: {{
                    type: 'category',
                    data: months,
                    axisLine: {{ lineStyle: {{ color: '#ddd' }} }},
                    axisLabel: {{ color: '#666', fontSize: 11 }}
                }},
                yAxis: {{
                    type: 'value',
                    min: 0,
                    max: 100,
                    axisLine: {{ show: false }},
                    axisLabel: {{ color: '#666', fontSize: 11 }},
                    splitLine: {{ lineStyle: {{ color: '#eef1f5', type: 'dashed' }} }}
                }},
                series: [{{
                    name: '公平感评分',
                    type: 'line',
                    data: scores,
                    smooth: true,
                    symbol: 'circle',
                    symbolSize: 8,
                    lineStyle: {{ width: 2, color: '#667eea' }},
                    itemStyle: {{ color: '#667eea' }},
                    areaStyle: {{ color: 'rgba(102, 126, 234, 0.1)' }}
                }}]
            }};
            trendChart.setOption(trendOption);
            window.addEventListener('resize', function() {{ trendChart.resize(); }});
        }})();
    </script>
</body>
</html>'''