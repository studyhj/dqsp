from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass
class KeyFrame:
    timestamp: float
    image_path: str


def _is_good_frame(frame: np.ndarray) -> bool:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # 过滤黑屏
    if gray.mean() < 15:
        return False
    # 过滤模糊帧（Laplacian 方差）
    if cv2.Laplacian(gray, cv2.CV_64F).var() < 50:
        return False
    return True


def extract_keyframes(video_path: str | Path, output_dir: str | Path, max_frames: int = 10) -> list[KeyFrame]:
    video_path = Path(video_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 先尝试用 scenedetect 检测场景切换（超时则跳过）
    scene_times = _detect_scenes(str(video_path))

    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps

    # 如果没有检测到足够场景，均匀采样补充
    if len(scene_times) < 3:
        count = min(max_frames, 10)
        scene_times = [duration * i / count for i in range(1, count + 1)]

    # 限制帧数
    if len(scene_times) > max_frames:
        step = len(scene_times) / max_frames
        scene_times = [scene_times[int(i * step)] for i in range(max_frames)]

    keyframes = []
    for ts in scene_times:
        cap.set(cv2.CAP_PROP_POS_MSEC, ts * 1000)
        ret, frame = cap.read()
        if ret and _is_good_frame(frame):
            img_path = output_dir / f"frame_{ts:.2f}.jpg"
            cv2.imwrite(str(img_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            keyframes.append(KeyFrame(timestamp=ts, image_path=str(img_path)))

    cap.release()
    return keyframes


def _detect_scenes(video_path: str) -> list[float]:
    import threading
    result = []
    def _run():
        try:
            from scenedetect import open_video, SceneManager
            from scenedetect.detectors import ContentDetector
            video = open_video(video_path)
            scene_manager = SceneManager()
            scene_manager.add_detector(ContentDetector(threshold=27.0))
            scene_manager.detect_scenes(video)
            for start, end in scene_manager.get_scene_list():
                result.append((start.get_seconds() + end.get_seconds()) / 2)
        except Exception:
            pass
    t = threading.Thread(target=_run)
    t.start()
    t.join(timeout=30)  # 最多等 30 秒，超时就用均匀采样
    return result
