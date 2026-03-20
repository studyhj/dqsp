import hashlib
import shutil
import tempfile
from pathlib import Path


def get_file_md5(file_path: str | Path) -> str:
    h = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def create_temp_dir(base: str | Path | None = None) -> Path:
    if base:
        tmp = Path(base) / "temp"
        tmp.mkdir(parents=True, exist_ok=True)
        return tmp
    return Path(tempfile.mkdtemp())


def cleanup_temp_dir(temp_dir: str | Path) -> None:
    p = Path(temp_dir)
    if p.exists():
        shutil.rmtree(p, ignore_errors=True)


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def format_size(size_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def format_duration(seconds: float) -> str:
    seconds = int(seconds)
    h, r = divmod(seconds, 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
