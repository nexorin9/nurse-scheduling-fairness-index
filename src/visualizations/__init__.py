"""
可视化模块包

提供 ECharts 图表生成功能：
- trend_chart: 公平感时序趋势图
- radar_chart: 公平感雷达图
- heatmap_chart: 公平感热力图
- scatter_chart: 工时vs公平感散点图
"""

from .trend_chart import (
    render_fairness_trend_chart,
    save_trend_chart_to_file,
)
from .radar_chart import (
    render_fairness_radar_chart,
    save_radar_chart_to_file,
    build_radar_data_from_analysis,
)
from .heatmap_chart import (
    render_fairness_heatmap,
    save_heatmap_to_file,
    build_heatmap_data_from_trends,
)
from .scatter_chart import (
    render_workload_vs_fairness_scatter,
    save_scatter_to_file,
    build_scatter_data_from_fairness,
)
from .report_generator import (
    generate_html_report,
    save_html_report,
)
from .individual_report import (
    generate_individual_html_report,
    save_individual_report,
)

__all__ = [
    "render_fairness_trend_chart",
    "save_trend_chart_to_file",
    "render_fairness_radar_chart",
    "save_radar_chart_to_file",
    "build_radar_data_from_analysis",
    "render_fairness_heatmap",
    "save_heatmap_to_file",
    "build_heatmap_data_from_trends",
    "render_workload_vs_fairness_scatter",
    "save_scatter_to_file",
    "build_scatter_data_from_fairness",
    "generate_html_report",
    "save_html_report",
    "generate_individual_html_report",
    "save_individual_report",
]
