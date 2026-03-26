"""
护理排班公平感指数系统 - CLI 入口

用法:
    python -m src.main --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --output output/
    python -m src.main --scheduling data/sample_scheduling.csv --output output/ --department 内科
    python -m src.main --scheduling data/sample_scheduling.csv --output output/ --nurse-id N001
"""

import argparse
import sys
from pathlib import Path

__version__ = "1.0.0"


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="nurse-scheduling-fairness-index",
        description="护理排班公平感指数系统 - 基于历史排班数据和投诉/离职记录，构建护士排班公平感量化模型",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s --scheduling data/sample_scheduling.csv --complaints data/sample_complaints.csv --output output/
  %(prog)s --scheduling data/sample_scheduling.csv --output output/ --department 内科
  %(prog)s --scheduling data/sample_scheduling.csv --output output/ --nurse-id N001 --format json
        """
    )

    # 版本信息
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}"
    )

    # 必需参数
    parser.add_argument(
        "--scheduling",
        required=True,
        type=str,
        help="排班CSV文件路径（必需）"
    )

    parser.add_argument(
        "--complaints",
        type=str,
        default=None,
        help="投诉CSV文件路径（可选）"
    )

    parser.add_argument(
        "--attrition",
        type=str,
        default=None,
        help="离职记录CSV文件路径（可选）"
    )

    parser.add_argument(
        "--output",
        type=str,
        default="./output",
        help="输出目录路径（默认: ./output）"
    )

    # 可选筛选参数
    parser.add_argument(
        "--nurse-id",
        type=str,
        default=None,
        help="筛选特定护士ID（可选）"
    )

    parser.add_argument(
        "--department",
        type=str,
        default=None,
        help="筛选特定科室，支持多科室用逗号分隔（可选）"
    )

    # 输出格式参数
    parser.add_argument(
        "--format",
        type=str,
        choices=["json", "csv", "markdown"],
        default="json",
        help="输出格式（默认: json）"
    )

    # 其他选项
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="安静模式，减少控制台输出"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="详细输出模式"
    )

    return parser


def validate_args(args: argparse.Namespace) -> list:
    """验证命令行参数组合

    Args:
        args: 解析后的参数对象

    Returns:
        错误信息列表（空列表表示校验通过）
    """
    errors = []

    # 检查排班文件是否存在
    if not Path(args.scheduling).exists():
        errors.append(f"排班文件不存在: {args.scheduling}")

    # 检查投诉文件是否存在（如果指定了）
    if args.complaints and not Path(args.complaints).exists():
        errors.append(f"投诉文件不存在: {args.complaints}")

    # 检查离职文件是否存在（如果指定了）
    if args.attrition and not Path(args.attrition).exists():
        errors.append(f"离职文件不存在: {args.attrition}")

    # 检查输出目录是否可写
    output_path = Path(args.output)
    if not output_path.exists():
        try:
            output_path.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            errors.append(f"无法创建输出目录: {args.output}, 错误: {e}")

    return errors


def print_banner():
    """打印系统横幅"""
    banner = """
╔══════════════════════════════════════════════════════════════════╗
║           护理排班公平感指数系统 v1.0.0                          ║
║           Nurse Scheduling Fairness Index System                ║
╚══════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_step(step: str, message: str, verbose_only: bool = False, quiet: bool = False):
    """打印步骤信息

    Args:
        step: 步骤名称（如 "[1/5]"）
        message: 消息内容
        verbose_only: 是否仅在verbose模式显示
        quiet: 是否安静模式
    """
    if quiet:
        return
    if verbose_only and not getattr(print_step, 'verbose', False):
        return
    print(f"{step} {message}")


def run_analysis(args: argparse.Namespace):
    """运行分析流程

    Args:
        args: 解析后的参数对象
    """
    from .data_models import (
    filter_by_department,
    filter_attrition_by_departments,
    filter_complaints_by_departments,
    read_scheduling_csv,
    read_complaint_csv,
    read_attrition_csv,
    validate_scheduling_data,
)
    from .engine import orchestrate_full_analysis, export_to_csv, export_to_markdown
    from .visualizations.report_generator import generate_html_report, save_html_report

    # 设置verbose标志
    print_step.verbose = args.verbose

    step = "[1/6]"
    if not args.quiet:
        print_step(step, f"加载排班数据: {args.scheduling}", quiet=args.quiet)

    # 加载排班数据
    scheduling_records = read_scheduling_csv(args.scheduling)

    # 校验排班数据
    validation_errors = validate_scheduling_data(scheduling_records)
    if validation_errors:
        if not args.quiet:
            print(f"警告: 发现 {len(validation_errors)} 个数据校验问题:")
            for err in validation_errors[:10]:
                print(f"  - {err}")
            if len(validation_errors) > 10:
                print(f"  ... 还有 {len(validation_errors) - 10} 个问题")

    # 应用护士ID筛选
    if args.nurse_id:
        step = "[2/6]"
        if not args.quiet:
            print_step(step, f"筛选护士: {args.nurse_id}", quiet=args.quiet)
        scheduling_records = [r for r in scheduling_records if r.nurse_id == args.nurse_id]
        if not scheduling_records:
            if not args.quiet:
                print(f"错误: 未找到护士ID为 {args.nurse_id} 的排班记录")
            return

    # 应用科室筛选
    if args.department:
        step = "[2/6]"
        departments = [d.strip() for d in args.department.split(',')]
        if not args.quiet:
            print_step(step, f"筛选科室: {', '.join(departments)}", quiet=args.quiet)
        scheduling_records = filter_by_department(scheduling_records, departments)
        if not scheduling_records:
            if not args.quiet:
                print(f"错误: 未找到科室为 {args.department} 的排班记录")
            return

    # 加载投诉数据
    complaint_records = []
    if args.complaints:
        step = "[3/6]"
        if not args.quiet:
            print_step(step, f"加载投诉数据: {args.complaints}", quiet=args.quiet)
        complaint_records = read_complaint_csv(args.complaints)

        # 筛选投诉记录
        if args.nurse_id:
            complaint_records = [c for c in complaint_records if c.nurse_id == args.nurse_id]
        if args.department:
            # 投诉记录中没有department字段，需要通过nurse_id关联
            nurse_ids = set(r.nurse_id for r in scheduling_records)
            complaint_records = filter_complaints_by_departments(complaint_records, nurse_ids)

    # 加载离职数据
    attrition_records = []
    if args.attrition:
        step = "[4/6]"
        if not args.quiet:
            print_step(step, f"加载离职数据: {args.attrition}", quiet=args.quiet)
        attrition_records = read_attrition_csv(args.attrition)

        # 筛选离职记录
        if args.nurse_id:
            attrition_records = [a for a in attrition_records if a.nurse_id == args.nurse_id]
        if args.department:
            nurse_ids = set(r.nurse_id for r in scheduling_records)
            attrition_records = filter_attrition_by_departments(attrition_records, nurse_ids)

    # 显示数据摘要
    if not args.quiet:
        step = "[5/6]"
        unique_nurses = len(set(r.nurse_id for r in scheduling_records))
        unique_depts = len(set(r.department for r in scheduling_records))
        date_range = f"{min(r.date for r in scheduling_records)} ~ {max(r.date for r in scheduling_records)}"
        print_step(step, f"数据摘要: {len(scheduling_records)} 条排班记录, {unique_nurses} 名护士, {unique_depts} 个科室", quiet=args.quiet)
        print_step("", f"日期范围: {date_range}", quiet=args.quiet)
        if complaint_records:
            print_step("", f"投诉记录: {len(complaint_records)} 条", quiet=args.quiet)
        if attrition_records:
            print_step("", f"离职记录: {len(attrition_records)} 条", quiet=args.quiet)

    # 运行核心分析引擎
    step = "[6/6]"
    if not args.quiet:
        print_step(step, f"运行分析引擎...", quiet=args.quiet)

    # 调用orchestrate_full_analysis生成JSON报告
    analysis_result = orchestrate_full_analysis(
        scheduling_records=scheduling_records,
        complaint_records=complaint_records,
        attrition_records=attrition_records,
        output_dir=args.output,
        include_trends=True,
        include_burnout=True,
    )

    # 生成HTML可视化报告
    if not args.quiet:
        print_step("", f"生成HTML可视化报告...", quiet=args.quiet)

    from pathlib import Path

    # 如果指定了 --nurse-id，生成个人报告
    if args.nurse_id:
        from .engine import get_nurse_individual_report
        from .visualizations.individual_report import save_individual_report

        if not args.quiet:
            print_step("", f"生成个人报告 for {args.nurse_id}...", quiet=args.quiet)

        # 生成单护士详细报告
        nurse_report = get_nurse_individual_report(
            nurse_id=args.nurse_id,
            scheduling_records=scheduling_records,
            complaint_records=complaint_records,
            attrition_records=attrition_records,
        )

        # 保存个人 HTML 报告
        individual_html_path = save_individual_report(
            nurse_report=nurse_report,
            file_path=str(Path(args.output) / f"nurse_{args.nurse_id}_report.html"),
        )

        # 保存个人 JSON 报告
        import json
        individual_json_path = Path(args.output) / f"nurse_{args.nurse_id}_report.json"
        with open(individual_json_path, "w", encoding="utf-8") as f:
            json.dump(nurse_report, f, ensure_ascii=False, indent=2)

        if not args.quiet:
            print_step("", f"个人报告: {individual_html_path}", quiet=args.quiet)
            print_step("", f"个人JSON: {individual_json_path}", quiet=args.quiet)

            # 输出公平感评分
            fairness_data = nurse_report.get("fairness", {})
            fairness_score = fairness_data.get("fairness_score", 0) if fairness_data else 0
            if fairness_score > 0:
                print(f"\n{'='*50}")
                print(f"护士 {args.nurse_id} 公平感评分: {fairness_score:.1f} / 100")
                print(f"{'='*50}\n")
    else:
        html_path = save_html_report(
            analysis_result,
            file_path=str(Path(args.output) / "fairness_dashboard.html"),
        )

        if not args.quiet:
            print_step("", f"HTML报告: {html_path}", quiet=args.quiet)

    # 根据 --format 参数导出相应格式
    if args.format == "csv":
        fairness_csv_path, burnout_csv_path = export_to_csv(analysis_result, args.output)
        if not args.quiet:
            print_step("", f"导出CSV: {fairness_csv_path}", quiet=args.quiet)
            if burnout_csv_path:
                print_step("", f"导出CSV: {burnout_csv_path}", quiet=args.quiet)
    elif args.format == "markdown":
        md_path = export_to_markdown(analysis_result, args.output)
        if not args.quiet:
            print_step("", f"导出Markdown: {md_path}", quiet=args.quiet)

    # 返回分析结果供后续处理
    return {
        'scheduling_records': scheduling_records,
        'complaint_records': complaint_records,
        'attrition_records': attrition_records,
        'args': args,
        'analysis_result': analysis_result
    }


def main():
    """CLI主入口"""
    parser = create_parser()
    args = parser.parse_args()

    # 打印横幅（非quiet模式）
    if not args.quiet:
        print_banner()

    # 验证参数
    errors = validate_args(args)
    if errors:
        print("错误:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)

    # 运行分析
    try:
        result = run_analysis(args)
        if not args.quiet:
            print("\n分析完成！")
            print(f"输出目录: {args.output}")
    except Exception as e:
        print(f"错误: 分析过程失败: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()