"""
可视化模块 - 综合HTML报告生成器

将所有可视化图表整合到一个综合 HTML 报告中，包含：
- 报告封面（项目名称、分析日期、数据概况）
- 目录导航
- 公平感总览
- 科室排名
- 倦怠风险预警
- 优化建议
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .heatmap_chart import render_fairness_heatmap
from .radar_chart import render_fairness_radar_chart
from .scatter_chart import render_workload_vs_fairness_scatter
from .trend_chart import render_fairness_trend_chart


def generate_html_report(
    analysis_result: Dict[str, Any],
    output_path: Optional[str] = None,
    project_name: str = "护理排班公平感指数系统",
    include_trends: bool = True,
    include_burnout: bool = True,
) -> str:
    """生成综合HTML分析报告

    Args:
        analysis_result: orchestrate_full_analysis 返回的完整分析结果
        output_path: 可选，输出 HTML 文件路径
        project_name: 项目名称
        include_trends: 是否包含趋势分析图表
        include_burnout: 是否包含倦怠风险图表

    Returns:
        HTML 字符串

    Example:
        >>> result = orchestrate_full_analysis(scheduling_records, ...)
        >>> html = generate_html_report(result, "output/dashboard.html")
    """
    metadata = analysis_result.get("metadata", {})
    fairness = analysis_result.get("fairness_analysis", {})
    workload = analysis_result.get("workload_stats", {})
    trend = analysis_result.get("trend_analysis", {})
    burnout = analysis_result.get("burnout_analysis", {})

    # 构建各部分 HTML
    sections_html = []

    # 1. 报告封面
    sections_html.append(_render_cover_section(project_name, metadata))

    # 2. 数据概览
    sections_html.append(_render_overview_section(metadata, fairness, workload, burnout))

    # 3. 公平感总览
    sections_html.append(_render_fairness_summary_section(fairness))

    # 4. 公平感趋势图
    if include_trends and trend:
        try:
            trend_html = render_fairness_trend_chart(
                trend.get("monthly", []),
                title="排班公平感月度趋势",
            )
            sections_html.append(_wrap_section("公平感趋势分析", trend_html, "trend-section"))
        except Exception as e:
            pass  # 趋势图数据不足时跳过

    # 5. 公平感热力图
    if include_trends and trend:
        try:
            # 热力图需要 department 字段，检查数据是否有该字段
            monthly_data = trend.get("monthly", [])
            if monthly_data and len(monthly_data) > 0 and "department" in monthly_data[0]:
                heatmap_html = render_fairness_heatmap(
                    monthly_data,
                    title="科室×月度公平感热力图",
                )
                sections_html.append(_wrap_section("公平感热力图", heatmap_html, "heatmap-section"))
        except Exception as e:
            pass  # 热力图数据格式不匹配时跳过

    # 6. 科室对比雷达图
    if trend:
        try:
            from .radar_chart import build_radar_data_from_analysis
            radar_data = build_radar_data_from_analysis(analysis_result)
            if radar_data:
                radar_html = render_fairness_radar_chart(
                    radar_data,
                    title="科室公平感多维对比",
                )
                sections_html.append(_wrap_section("科室公平感雷达图", radar_html, "radar-section"))
        except Exception as e:
            pass  # 雷达图数据不足时跳过

    # 7. 工时vs公平感散点图
    if fairness and workload:
        try:
            from .scatter_chart import build_scatter_data_from_fairness
            scatter_data = build_scatter_data_from_fairness(fairness, workload)
            if scatter_data:
                scatter_html = render_workload_vs_fairness_scatter(
                    scatter_data,
                    title="个人工时 vs 公平感评分",
                )
                sections_html.append(_wrap_section("工时与公平感关系", scatter_html, "scatter-section"))
        except Exception as e:
            pass  # 散点图数据不足时跳过

    # 8. 科室排名
    sections_html.append(_render_department_ranking_section(fairness, trend))

    # 9. 倦怠风险预警
    if include_burnout and burnout:
        sections_html.append(_render_burnout_section(burnout))

    # 10. 优化建议
    sections_html.append(_render_optimization_suggestions(fairness, burnout, trend))

    # 组装完整 HTML
    html = _REPORT_TEMPLATE.format(
        project_name=project_name,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        sections_html="\n".join(sections_html),
        table_of_contents=_build_toc(),
    )

    # 如果指定了输出路径，保存文件
    if output_path:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html)

    return html


def _render_cover_section(project_name: str, metadata: Dict) -> str:
    """渲染报告封面"""
    record_counts = metadata.get("record_counts", {})
    return f'''
    <div class="cover-section" id="cover">
        <div class="cover-content">
            <div class="cover-badge">数据分析报告</div>
            <h1 class="cover-title">{project_name}</h1>
            <div class="cover-subtitle">Nursing Scheduling Fairness Index System</div>
            <div class="cover-divider"></div>
            <div class="cover-meta">
                <div class="cover-meta-item">
                    <span class="cover-meta-label">生成时间</span>
                    <span class="cover-meta-value">{datetime.now().strftime("%Y年%m月%d日 %H:%M")}</span>
                </div>
                <div class="cover-meta-item">
                    <span class="cover-meta-label">数据记录</span>
                    <span class="cover-meta-value">{record_counts.get("scheduling", 0)} 条排班记录</span>
                </div>
                <div class="cover-meta-item">
                    <span class="cover-meta-label">覆盖范围</span>
                    <span class="cover-meta-value">{metadata.get("nurses", 0)} 名护士 / {metadata.get("departments", 0)} 个科室</span>
                </div>
            </div>
        </div>
    </div>
    '''


def _render_overview_section(
    metadata: Dict,
    fairness: Dict,
    workload: Dict,
    burnout: Dict,
) -> str:
    """渲染数据概览部分"""
    record_counts = metadata.get("record_counts", {})
    fairness_summary = fairness.get("summary", {})
    workload_summary = workload.get("summary", {}) if workload else {}
    burnout_summary = burnout.get("summary", {}) if burnout else {}

    return f'''
    <div class="section" id="overview">
        <h2 class="section-title">数据概览</h2>
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-icon stat-icon-blue">📋</div>
                <div class="stat-content">
                    <div class="stat-value">{record_counts.get("scheduling", 0):,}</div>
                    <div class="stat-label">排班记录</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon stat-icon-green">👩‍⚕️</div>
                <div class="stat-content">
                    <div class="stat-value">{metadata.get("nurses", 0)}</div>
                    <div class="stat-label">护士人数</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon stat-icon-orange">🏥</div>
                <div class="stat-content">
                    <div class="stat-value">{metadata.get("departments", 0)}</div>
                    <div class="stat-label">科室数量</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon stat-icon-purple">📊</div>
                <div class="stat-content">
                    <div class="stat-value">{fairness_summary.get("avg_fairness_score", 0):.1f}</div>
                    <div class="stat-label">平均公平感</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon stat-icon-red">⏰</div>
                <div class="stat-content">
                    <div class="stat-value">{workload_summary.get("avg_hours_per_nurse", 0):.0f}h</div>
                    <div class="stat-label">人均工时</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon stat-icon-yellow">⚠️</div>
                <div class="stat-content">
                    <div class="stat-value">{burnout_summary.get("high_risk_count", 0)}</div>
                    <div class="stat-label">高倦怠风险</div>
                </div>
            </div>
        </div>
    </div>
    '''


def _render_fairness_summary_section(fairness: Dict) -> str:
    """渲染公平感总览部分"""
    summary = fairness.get("summary", {})
    high_risk = fairness.get("high_risk_nurses", [])

    risk_bar = ""
    if summary.get("total_nurses", 0) > 0:
        high_risk_pct = summary.get("high_risk_count", 0) / summary.get("total_nurses", 1) * 100
        risk_bar = f'''
        <div class="risk-bar-container">
            <div class="risk-bar">
                <div class="risk-bar-fill risk-bar-high" style="width: {high_risk_pct:.1f}%"></div>
            </div>
            <span class="risk-bar-label">高风险占比 {high_risk_pct:.1f}%</span>
        </div>
        '''

    high_risk_list = ""
    if high_risk:
        items = []
        for nurse in high_risk[:5]:
            items.append(f'<li>护士 {nurse.get("nurse_id", "N/A")} - 评分 {nurse.get("fairness_score", 0):.1f}</li>')
        high_risk_list = f"<ul class='high-risk-list'>{''.join(items)}</ul>"

    return f'''
    <div class="section" id="fairness-summary">
        <h2 class="section-title">公平感评分总览</h2>
        <div class="summary-cards">
            <div class="summary-card">
                <div class="summary-card-header">整体评分</div>
                <div class="summary-card-value score-{_get_score_class(summary.get('avg_fairness_score', 0))}">
                    {summary.get("avg_fairness_score", 0):.1f}
                </div>
                <div class="summary-card-subtitle">满分100分</div>
            </div>
            <div class="summary-card">
                <div class="summary-card-header">最高评分</div>
                <div class="summary-card-value score-high">{summary.get("max_fairness_score", 0):.1f}</div>
                <div class="summary-card-subtitle">最优护士</div>
            </div>
            <div class="summary-card">
                <div class="summary-card-header">最低评分</div>
                <div class="summary-card-value score-low">{summary.get("min_fairness_score", 0):.1f}</div>
                <div class="summary-card-subtitle">需关注</div>
            </div>
            <div class="summary-card">
                <div class="summary-card-header">高风险人数</div>
                <div class="summary-card-value score-risk">{summary.get("high_risk_count", 0)}</div>
                <div class="summary-card-subtitle">评分&lt;60分</div>
            </div>
        </div>
        {risk_bar}
        {high_risk_list}
    </div>
    '''


def _render_department_ranking_section(fairness: Dict, trend: Dict) -> str:
    """渲染科室排名部分"""
    per_group = fairness.get("per_group", [])

    if not per_group:
        return '<div class="section" id="department-ranking"><h2 class="section-title">科室排名</h2><p class="empty-message">暂无比科室数据</p></div>'

    # 按公平感评分排序
    sorted_groups = sorted(per_group, key=lambda x: x.get("avg_fairness_score", 0))

    rows = []
    for i, group in enumerate(sorted_groups):
        score = group.get("avg_fairness_score", 0)
        score_class = _get_score_class(score)
        # 处理字段名兼容：nurse_count 可能不存在，std_deviation 可能叫 fairness_std
        nurse_count = group.get("nurse_count", 0) or group.get("total_nurses", 0)
        std_dev = group.get("std_deviation", 0) or group.get("fairness_std", 0)
        rows.append(f'''
        <tr>
            <td class="rank-cell">{i + 1}</td>
            <td>{group.get("group_name", "未知")}</td>
            <td class="score-{score_class}">{score:.1f}</td>
            <td>{nurse_count}人</td>
            <td>{std_dev:.1f}</td>
        </tr>
        ''')

    return f'''
    <div class="section" id="department-ranking">
        <h2 class="section-title">科室公平感排名</h2>
        <table class="ranking-table">
            <thead>
                <tr>
                    <th>排名</th>
                    <th>科室</th>
                    <th>公平感评分</th>
                    <th>护士人数</th>
                    <th>标准差</th>
                </tr>
            </thead>
            <tbody>
                {"".join(rows)}
            </tbody>
        </table>
    </div>
    '''


def _render_burnout_section(burnout: Dict) -> str:
    """渲染倦怠风险预警部分"""
    summary = burnout.get("summary", {})
    high_risk_nurses = burnout.get("high_risk_nurses", [])
    high_risk_depts = burnout.get("high_risk_departments", [])

    # 高风险护士列表
    nurse_rows = []
    for nurse in high_risk_nurses[:10]:
        nurse_rows.append(f'''
        <tr>
            <td>{nurse.get("nurse_id", "N/A")}</td>
            <td>{nurse.get("department", "未知")}</td>
            <td class="score-risk">{nurse.get("burnout_risk_score", 0):.1f}</td>
            <td><span class="risk-tag risk-{nurse.get('risk_level', '低风险').lower()}">{nurse.get("risk_level", "低风险")}</span></td>
        </tr>
        ''')

    nurse_table = f'''
    <table class="ranking-table">
        <thead>
            <tr><th>护士ID</th><th>科室</th><th>倦怠风险</th><th>风险等级</th></tr>
        </thead>
        <tbody>{"".join(nurse_rows)}</tbody>
    </table>
    ''' if nurse_rows else "<p class='empty-message'>暂无高风险护士</p>"

    # 高风险科室
    dept_rows = []
    for dept in high_risk_depts[:5]:
        dept_rows.append(f'''
        <tr>
            <td>{dept.get("department", "未知")}</td>
            <td class="score-risk">{dept.get("avg_burnout_score", 0):.1f}</td>
            <td><span class="risk-tag risk-{dept.get('risk_level', '低风险').lower()}">{dept.get("risk_level", "低风险")}</span></td>
            <td>{dept.get("high_risk_count", 0)}人</td>
        </tr>
        ''')

    dept_table = f'''
    <table class="ranking-table">
        <thead>
            <tr><th>科室</th><th>平均倦怠分</th><th>风险等级</th><th>高风险人数</th></tr>
        </thead>
        <tbody>{"".join(dept_rows)}</tbody>
    </table>
    ''' if dept_rows else "<p class='empty-message'>暂无高风险科室</p>"

    return f'''
    <div class="section" id="burnout-warning">
        <h2 class="section-title">倦怠风险预警</h2>
        <div class="burnout-summary">
            <div class="burnout-stat">
                <span class="burnout-stat-value">{summary.get("avg_burnout_score", 0):.1f}</span>
                <span class="burnout-stat-label">平均倦怠风险</span>
            </div>
            <div class="burnout-stat">
                <span class="burnout-stat-value">{summary.get("high_risk_count", 0)}</span>
                <span class="burnout-stat-label">高风险护士</span>
            </div>
            <div class="burnout-stat">
                <span class="burnout-stat-value">{summary.get("high_risk_dept_count", 0)}</span>
                <span class="burnout-stat-label">高风险科室</span>
            </div>
        </div>

        <h3 class="subsection-title">高风险护士TOP10</h3>
        {nurse_table}

        <h3 class="subsection-title">高风险科室</h3>
        {dept_table}
    </div>
    '''


def _render_optimization_suggestions(fairness: Dict, burnout: Dict, trend: Dict) -> str:
    """渲染优化建议部分"""
    suggestions = []

    # 基于公平感评分的建议
    fairness_summary = fairness.get("summary", {})
    if fairness_summary.get("high_risk_count", 0) > 0:
        suggestions.append({
            "icon": "⚖️",
            "title": "关注低公平感护士",
            "content": f"有 {fairness_summary.get('high_risk_count', 0)} 名护士公平感评分低于60分，建议排班时适当调整工作量分配，优先安排经验丰富的高年资护士帮带。",
            "priority": "high",
        })

    # 基于倦怠风险的建议
    burnout_summary = burnout.get("summary", {}) if burnout else {}
    if burnout_summary.get("high_risk_count", 0) > 3:
        suggestions.append({
            "icon": "🛡️",
            "title": "倦怠风险干预",
            "content": f"检测到 {burnout_summary.get('high_risk_count', 0)} 名高倦怠风险护士，建议科室护士长关注其工作状态，必要时调整排班或安排心理疏导。",
            "priority": "high",
        })

    # 基于趋势的建议
    overall_trend = trend.get("overall_trend", {}) if trend else {}
    if overall_trend.get("trend_direction") == "declining":
        suggestions.append({
            "icon": "📉",
            "title": "公平感下降趋势",
            "content": f"整体公平感呈下降趋势（斜率: {overall_trend.get('slope', 0):.2f}），建议审视近期排班政策变化，分析下降原因并及时调整。",
            "priority": "medium",
        })

    # 基于工时差异的建议
    per_group = fairness.get("per_group", [])
    high_var_groups = [g for g in per_group if g.get("std_deviation", 0) > 20]
    if high_var_groups:
        depts = ", ".join([g.get("group_name", "") for g in high_var_groups[:3]])
        suggestions.append({
            "icon": "📊",
            "title": "组内工时差异过大",
            "content": f"科室 {depts} 内部工时标准差超过20小时，建议核查排班分配逻辑，确保公平性。",
            "priority": "medium",
        })

    # 默认建议
    if not suggestions:
        suggestions.append({
            "icon": "✅",
            "title": "运行状况良好",
            "content": "当前排班公平感整体良好，建议继续保持现有的排班轮换机制，定期监控各项指标变化。",
            "priority": "low",
        })

    suggestion_cards = []
    for s in suggestions:
        priority_class = f"priority-{s.get('priority', 'low')}"
        suggestion_cards.append(f'''
        <div class="suggestion-card {priority_class}">
            <div class="suggestion-icon">{s.get("icon", "💡")}</div>
            <div class="suggestion-content">
                <div class="suggestion-title">{s.get("title", "")}</div>
                <div class="suggestion-text">{s.get("content", "")}</div>
            </div>
        </div>
        ''')

    return f'''
    <div class="section" id="optimization">
        <h2 class="section-title">优化建议</h2>
        <div class="suggestions-container">
            {"".join(suggestion_cards)}
        </div>
    </div>
    '''


def _wrap_section(title: str, content: str, section_id: str) -> str:
    """将内容包装为带标题的区块"""
    return f'''
    <div class="section" id="{section_id}">
        <h2 class="section-title">{title}</h2>
        <div class="chart-wrapper">
            {content}
        </div>
    </div>
    '''


def _build_toc() -> str:
    """构建目录"""
    toc_items = [
        ("概览", "overview"),
        ("公平感总览", "fairness-summary"),
        ("公平感趋势", "trend-section"),
        ("公平感热力图", "heatmap-section"),
        ("科室雷达图", "radar-section"),
        ("工时与公平感", "scatter-section"),
        ("科室排名", "department-ranking"),
        ("倦怠风险预警", "burnout-warning"),
        ("优化建议", "optimization"),
    ]

    items = []
    for title, section_id in toc_items:
        items.append(f'<li><a href="#{section_id}">{title}</a></li>')

    return f'<ul class="toc-list">{"".join(items)}</ul>'


def _get_score_class(score: float) -> str:
    """根据评分返回CSS类名"""
    if score >= 90:
        return "high"
    elif score >= 70:
        return "medium"
    elif score >= 50:
        return "low"
    else:
        return "risk"


def save_html_report(
    analysis_result: Dict[str, Any],
    file_path: str,
    project_name: str = "护理排班公平感指数系统",
    **kwargs
) -> str:
    """保存综合HTML报告到文件

    Args:
        analysis_result: 完整分析结果
        file_path: 输出文件路径
        project_name: 项目名称
        **kwargs: 其他传递给 generate_html_report 的参数

    Returns:
        保存的文件路径
    """
    html = generate_html_report(
        analysis_result=analysis_result,
        project_name=project_name,
        **kwargs
    )
    output_file = Path(file_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    return str(output_file)


# 综合HTML报告模板
_REPORT_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name} - 分析报告</title>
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
            justify-content: space-between;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            z-index: 1000;
        }}
        .navbar-brand {{
            color: white;
            font-size: 18px;
            font-weight: 600;
        }}
        .navbar-toc {{
            display: flex;
            gap: 8px;
        }}
        .navbar-toc a {{
            color: rgba(255,255,255,0.85);
            text-decoration: none;
            font-size: 13px;
            padding: 6px 12px;
            border-radius: 4px;
            transition: all 0.2s;
        }}
        .navbar-toc a:hover {{
            background: rgba(255,255,255,0.2);
            color: white;
        }}

        /* 主容器 */
        .main-container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 80px 24px 48px;
        }}

        /* 封面 */
        .cover-section {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 20px;
            padding: 60px 48px;
            margin-bottom: 32px;
            color: white;
            text-align: center;
            box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
        }}
        .cover-badge {{
            display: inline-block;
            background: rgba(255,255,255,0.2);
            padding: 6px 16px;
            border-radius: 20px;
            font-size: 13px;
            margin-bottom: 20px;
        }}
        .cover-title {{
            font-size: 42px;
            font-weight: 700;
            margin-bottom: 8px;
            letter-spacing: 2px;
        }}
        .cover-subtitle {{
            font-size: 16px;
            opacity: 0.85;
            margin-bottom: 32px;
        }}
        .cover-divider {{
            width: 80px;
            height: 3px;
            background: rgba(255,255,255,0.5);
            margin: 0 auto 32px;
            border-radius: 2px;
        }}
        .cover-meta {{
            display: flex;
            justify-content: center;
            gap: 48px;
            flex-wrap: wrap;
        }}
        .cover-meta-item {{
            text-align: center;
        }}
        .cover-meta-label {{
            display: block;
            font-size: 12px;
            opacity: 0.8;
            margin-bottom: 4px;
        }}
        .cover-meta-value {{
            font-size: 16px;
            font-weight: 600;
        }}

        /* 目录 */
        .toc-section {{
            background: white;
            border-radius: 12px;
            padding: 24px 32px;
            margin-bottom: 32px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.06);
        }}
        .toc-title {{
            font-size: 16px;
            font-weight: 600;
            color: #667eea;
            margin-bottom: 16px;
        }}
        .toc-list {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            list-style: none;
        }}
        .toc-list li a {{
            color: #666;
            text-decoration: none;
            font-size: 13px;
            padding: 6px 14px;
            background: #f5f7fa;
            border-radius: 6px;
            transition: all 0.2s;
        }}
        .toc-list li a:hover {{
            background: #667eea;
            color: white;
        }}

        /* 内容区块 */
        .section {{
            background: white;
            border-radius: 12px;
            padding: 28px 32px;
            margin-bottom: 24px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.06);
        }}
        .section-title {{
            font-size: 20px;
            font-weight: 600;
            color: #333;
            margin-bottom: 24px;
            padding-bottom: 12px;
            border-bottom: 2px solid #eef1f5;
        }}
        .subsection-title {{
            font-size: 16px;
            font-weight: 600;
            color: #555;
            margin: 24px 0 16px;
        }}

        /* 统计卡片网格 */
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 16px;
        }}
        .stat-card {{
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 20px;
            background: linear-gradient(135deg, #f8f9ff 0%, #f0f2ff 100%);
            border-radius: 12px;
            border: 1px solid #e8ebfa;
        }}
        .stat-icon {{
            font-size: 28px;
            width: 50px;
            height: 50px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 12px;
        }}
        .stat-icon-blue {{ background: #e6f0ff; }}
        .stat-icon-green {{ background: #e6f7ef; }}
        .stat-icon-orange {{ background: #fff3e6; }}
        .stat-icon-purple {{ background: #f3e6ff; }}
        .stat-icon-red {{ background: #ffe6e6; }}
        .stat-icon-yellow {{ background: #fff8e6; }}
        .stat-content {{
            flex: 1;
        }}
        .stat-value {{
            font-size: 26px;
            font-weight: 700;
            color: #333;
            line-height: 1.2;
        }}
        .stat-label {{
            font-size: 13px;
            color: #888;
            margin-top: 2px;
        }}

        /* 公平感汇总卡片 */
        .summary-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 16px;
            margin-bottom: 20px;
        }}
        .summary-card {{
            text-align: center;
            padding: 20px 16px;
            background: #f8f9fa;
            border-radius: 10px;
        }}
        .summary-card-header {{
            font-size: 13px;
            color: #888;
            margin-bottom: 8px;
        }}
        .summary-card-value {{
            font-size: 32px;
            font-weight: 700;
            line-height: 1.2;
        }}
        .summary-card-subtitle {{
            font-size: 11px;
            color: #aaa;
            margin-top: 4px;
        }}
        .score-high {{ color: #52c41a; }}
        .score-medium {{ color: #faad14; }}
        .score-low {{ color: #fa8c16; }}
        .score-risk {{ color: #ff4d4f; }}

        /* 风险条 */
        .risk-bar-container {{
            display: flex;
            align-items: center;
            gap: 12px;
            margin: 20px 0;
        }}
        .risk-bar {{
            flex: 1;
            height: 10px;
            background: #f0f0f0;
            border-radius: 5px;
            overflow: hidden;
        }}
        .risk-bar-fill {{
            height: 100%;
            border-radius: 5px;
            transition: width 0.5s ease;
        }}
        .risk-bar-high {{ background: linear-gradient(90deg, #ff6b6b, #ff4d4f); }}
        .risk-bar-label {{
            font-size: 12px;
            color: #888;
            white-space: nowrap;
        }}

        /* 高风险列表 */
        .high-risk-list {{
            list-style: none;
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 16px;
        }}
        .high-risk-list li {{
            background: #fff2f0;
            color: #ff4d4f;
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 13px;
            border: 1px solid #ffccc7;
        }}

        /* 排名表格 */
        .ranking-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 16px;
            font-size: 14px;
        }}
        .ranking-table th {{
            background: #f8f9fa;
            padding: 12px 16px;
            text-align: left;
            font-weight: 600;
            color: #555;
            border-bottom: 2px solid #eef1f5;
        }}
        .ranking-table td {{
            padding: 12px 16px;
            border-bottom: 1px solid #f0f0f0;
        }}
        .ranking-table tr:hover td {{
            background: #fafafa;
        }}
        .rank-cell {{
            font-weight: 700;
            color: #667eea;
        }}

        /* 风险标签 */
        .risk-tag {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: 500;
        }}
        .risk-极高风险, .risk-high {{ background: #fff1f0; color: #ff4d4f; }}
        .risk-高风险, .risk-medium {{ background: #fff7e6; color: #fa8c16; }}
        .risk-中风险, .risk-low {{ background: #f9f0ff; color: #722ed1; }}
        .risk-低风险 {{ background: #f6ffed; color: #52c41a; }}

        /* 倦怠风险区块 */
        .burnout-summary {{
            display: flex;
            gap: 24px;
            margin-bottom: 24px;
            padding: 20px;
            background: linear-gradient(135deg, #fff5f5 0%, #fff0f0 100%);
            border-radius: 12px;
            border: 1px solid #ffd8d8;
        }}
        .burnout-stat {{
            text-align: center;
            flex: 1;
        }}
        .burnout-stat-value {{
            display: block;
            font-size: 28px;
            font-weight: 700;
            color: #ff4d4f;
        }}
        .burnout-stat-label {{
            font-size: 12px;
            color: #888;
        }}

        /* 优化建议 */
        .suggestions-container {{
            display: flex;
            flex-direction: column;
            gap: 16px;
        }}
        .suggestion-card {{
            display: flex;
            gap: 16px;
            padding: 20px;
            border-radius: 10px;
            border-left: 4px solid;
        }}
        .suggestion-card.priority-high {{
            background: #fff7f7;
            border-color: #ff4d4f;
        }}
        .suggestion-card.priority-medium {{
            background: #fffbf0;
            border-color: #faad14;
        }}
        .suggestion-card.priority-low {{
            background: #f6ffed;
            border-color: #52c41a;
        }}
        .suggestion-icon {{
            font-size: 24px;
            width: 40px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        }}
        .suggestion-content {{
            flex: 1;
        }}
        .suggestion-title {{
            font-weight: 600;
            font-size: 15px;
            margin-bottom: 4px;
            color: #333;
        }}
        .suggestion-text {{
            font-size: 13px;
            color: #666;
            line-height: 1.6;
        }}

        /* 图表包装器 */
        .chart-wrapper {{
            background: #fafbfc;
            border-radius: 10px;
            padding: 20px;
            border: 1px solid #eef1f5;
        }}

        /* 空数据提示 */
        .empty-message {{
            text-align: center;
            padding: 40px;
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

        /* 响应式 */
        @media (max-width: 768px) {{
            .navbar-toc {{ display: none; }}
            .cover-title {{ font-size: 28px; }}
            .cover-meta {{ gap: 24px; }}
            .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
        }}
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">{project_name}</div>
        <div class="navbar-toc">
            <a href="#overview">概览</a>
            <a href="#fairness-summary">公平感</a>
            <a href="#trend-section">趋势</a>
            <a href="#burnout-warning">倦怠</a>
            <a href="#optimization">建议</a>
        </div>
    </nav>

    <div class="main-container">
        {sections_html}
        <div class="footer">
            <p>报告生成时间: {generated_at}</p>
            <p>护理排班公平感指数系统 v1.0</p>
        </div>
    </div>

    <script>
        // 平滑滚动
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {{
            anchor.addEventListener('click', function (e) {{
                e.preventDefault();
                const target = document.querySelector(this.getAttribute('href'));
                if (target) {{
                    target.scrollIntoView({{
                        behavior: 'smooth',
                        block: 'start'
                    }});
                }}
            }});
        }});

        // ECharts 响应式
        window.addEventListener('resize', function() {{
            document.querySelectorAll('div[id$="-chart"]').forEach(function(dom) {{
                if (dom EchartsInstance) {{
                    dom.EchartsInstance.resize();
                }}
            }});
        }});

        // 自动初始化 ECharts 实例
        document.querySelectorAll('[id$="-chart"]').forEach(function(dom) {{
            try {{
                var instance = echarts.getInstanceByDom(dom);
                if (instance) {{
                    dom.EchartsInstance = instance;
                }}
            }} catch(e) {{}}
        }});
    </script>
</body>
</html>'''
