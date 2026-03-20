import subprocess
from pathlib import Path

from ..models.video import VideoFile

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".flv", ".webm", ".wmv", ".m4v", ".ts"}


def get_video_duration(file_path: Path) -> float:
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(file_path)],
            capture_output=True, timeout=10
        )
        return float(result.stdout.decode('utf-8', errors='ignore').strip())
    except Exception:
        return 0.0


def scan_folder(folder_path: str) -> list[VideoFile]:
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        raise ValueError(f"路径不存在或不是文件夹：{folder_path}")

    videos = []
    for p in sorted(folder.rglob("*")):
        if p.suffix.lower() in VIDEO_EXTENSIONS and p.is_file():
            size_mb = p.stat().st_size / (1024 * 1024)
            duration = get_video_duration(p)
            videos.append(VideoFile(path=p, name=p.name, size_mb=size_mb, duration=duration))

    return videos
