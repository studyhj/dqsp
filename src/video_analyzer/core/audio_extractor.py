import subprocess
from pathlib import Path


def extract_audio(video_path: str | Path, output_dir: str | Path) -> Path:
    video_path = Path(video_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    audio_path = output_dir / f"{video_path.stem}_audio.wav"
    if audio_path.exists():
        return audio_path

    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vn",                    # 不要视频流
        "-acodec", "pcm_s16le",   # 16-bit PCM
        "-ar", "16000",           # 16kHz 采样率（Whisper 要求）
        "-ac", "1",               # 单声道
        str(audio_path)
    ]
    result = subprocess.run(cmd, capture_output=True, timeout=600)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg 提取音频失败：{result.stderr[-500:].decode('utf-8', errors='ignore')}")

    return audio_path
