from pathlib import Path
from typing import Generator
import subprocess
import sys

import gradio as gr

from ..models.config import ProcessingConfig
from ..core.pipeline import run_pipeline

TEMPLATE_DIR = Path(__file__).parent.parent.parent.parent / "templates"


def _pick_folder() -> str:
    code = (
        "import tkinter as tk\n"
        "from tkinter import filedialog\n"
        "root = tk.Tk()\n"
        "root.withdraw()\n"
        "root.wm_attributes('-topmost', 1)\n"
        "path = filedialog.askdirectory(title='Select Folder')\n"
        "print(path)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=120
    )
    return result.stdout.strip()


def _validate_inputs(folder_path: str) -> str | None:
    if not folder_path.strip():
        return "请选择视频文件夹路径"
    if not Path(folder_path.strip()).exists():
        return f"路径不存在：{folder_path}"
    return None


def analyze(
    folder_path: str,
    whisper_model: str,
    language: str,
    output_dir: str,
) -> Generator:
    error = _validate_inputs(folder_path)
    if error:
        yield error, 0
        return

    yield f"正在加载 Whisper 模型({whisper_model})，首次运行需下载...", 0
    try:
        from faster_whisper import WhisperModel
        WhisperModel(whisper_model, device="cpu", compute_type="int8")
        yield "Whisper 模型加载完成\n", 0
    except Exception as e:
        yield f"Whisper 模型加载失败：{e}", 0
        return

    config = ProcessingConfig(
        whisper_model=whisper_model,
        language=language,
        output_dir=output_dir.strip() or "./output",
    )

    log_lines: list[str] = []

    total_videos = 0
    done_videos = 0
    for message, pct, analysis in run_pipeline(folder_path.strip(), config, TEMPLATE_DIR):
        log_lines.append(message)
        if "找到" in message and "个视频文件" in message:
            try:
                total_videos = int(message.split("找到")[1].split("个")[0].strip())
            except Exception:
                pass
        if analysis is not None:
            done_videos += 1
        bar = int(done_videos / total_videos * 100) if total_videos else int(pct * 100)
        yield "\n".join(log_lines), bar


def get_results(output_dir: str) -> list:
    """分析完成后单独读取结果"""
    import json
    progress_file = Path(output_dir) / "progress.json"
    if not progress_file.exists():
        return []
    # 读取输出目录下的所有 md 文件名作为结果
    rows = []
    out = Path(output_dir)
    for f in sorted(out.glob("*_summary.md")):
        rows.append([f.stem.replace("_summary", ""), str(f)])
    return rows


def create_app() -> gr.Blocks:
    with gr.Blocks(title="视频内容分析助手") as demo:
        gr.Markdown("# Video Analyzer - 视频内容分析助手")
        gr.Markdown("选择本地视频文件夹，自动提取语音、分析画面，生成详细总结报告")

        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 分析配置")

                with gr.Row():
                    folder_input = gr.Textbox(
                        label="视频路径",
                        placeholder="点击右侧按钮选择文件夹",
                        lines=1,
                        scale=4,
                    )
                    folder_btn = gr.Button("选择", scale=1, min_width=60)

                with gr.Row():
                    whisper_model = gr.Dropdown(
                        label="Whisper 模型",
                        choices=["tiny", "base", "small", "medium"],
                        value="tiny",
                        info="tiny=快，small=准",
                    )
                    language = gr.Dropdown(
                        label="视频语言",
                        choices=["auto", "zh", "en", "ja", "ko"],
                        value="auto",
                    )

                with gr.Row():
                    output_dir = gr.Textbox(
                        label="报告保存目录",
                        value="./output",
                        lines=1,
                        scale=4,
                    )
                    output_btn = gr.Button("选择", scale=1, min_width=60)

                with gr.Row():
                    start_btn = gr.Button("开始分析", variant="primary", scale=2)
                    stop_btn = gr.Button("停止", variant="stop", scale=1)

            with gr.Column(scale=2):
                gr.Markdown("### 分析进度")
                progress_bar = gr.Slider(
                    minimum=0, maximum=100, value=0, step=1,
                    label="进度 %",
                )
                log_box = gr.Textbox(
                    label="实时日志",
                    lines=16,
                    max_lines=24,
                    interactive=False,
                )

        gr.Markdown("### 分析结果")
        results_table = gr.Dataframe(
            headers=["视频文件名", "内容概述", "关键词", "核心结论"],
            datatype=["str", "str", "str", "str"],
            label="各视频总结",
            wrap=True,
            interactive=False,
        )

        folder_btn.click(fn=_pick_folder, outputs=folder_input)
        output_btn.click(fn=_pick_folder, outputs=output_dir)

        analyze_event = start_btn.click(
            fn=analyze,
            inputs=[folder_input, whisper_model, language, output_dir],
            outputs=[log_box, progress_bar],
        )
        stop_btn.click(fn=None, cancels=[analyze_event])

    return demo
