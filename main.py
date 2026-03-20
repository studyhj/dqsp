import os
import sys
from pathlib import Path

# 确保 src 目录在 Python 路径中
sys.path.insert(0, str(Path(__file__).parent))

# 自动查找并注入 ffmpeg 路径
def _ensure_ffmpeg():
    import shutil
    if shutil.which("ffmpeg"):
        return  # 已在 PATH 中

    # winget 默认安装位置
    candidates = [
        Path.home() / "AppData/Local/Microsoft/WinGet/Packages",
    ]
    for base in candidates:
        if not base.exists():
            continue
        for p in base.rglob("ffmpeg.exe"):
            bin_dir = str(p.parent)
            os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")
            return

_ensure_ffmpeg()

from src.video_analyzer.web.app import create_app

if __name__ == "__main__":
    app = create_app()
    app.queue()
    app.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
        inbrowser=True,
    )
