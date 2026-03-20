from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..models.video import VideoAnalysis
from ..utils.file_utils import format_duration


def _get_env(template_dir: str | Path) -> Environment:
    return Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape([]),
        trim_blocks=True,
        lstrip_blocks=True,
    )


def generate_report(
    analysis: VideoAnalysis,
    output_dir: str | Path,
    template_dir: str | Path,
) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    env = _get_env(template_dir)
    template = env.get_template("report.md.j2")

    safe_name = "".join(c if c.isalnum() or c in "-_." else "_" for c in analysis.file_name)
    output_path = output_dir / f"{safe_name}_summary.md"

    content = template.render(
        analysis=analysis,
        format_duration=format_duration,
        now=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    output_path.write_text(content, encoding="utf-8")
    return output_path


def generate_combined_report(
    analyses: list[VideoAnalysis],
    output_dir: str | Path,
) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    lines = [
        f"# 视频批量分析报告",
        f"\n生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"\n共分析 {len(analyses)} 个视频\n",
        "---\n",
    ]

    for i, a in enumerate(analyses, 1):
        lines.append(f"## {i}. {a.file_name}")
        lines.append(f"\n- **时长**：{format_duration(a.duration)}")
        lines.append(f"- **主题**：{', '.join(a.topics) if a.topics else '无'}")
        lines.append(f"- **关键词**：{', '.join(a.keywords) if a.keywords else '无'}")
        lines.append(f"\n**概述**：{a.summary}")
        lines.append(f"\n**结论**：{a.conclusion}\n")
        lines.append("---\n")

    output_path = output_dir / "combined_report.md"
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path
