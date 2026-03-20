from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class VideoFile:
    path: Path
    name: str
    size_mb: float
    duration: float = 0.0  # seconds


@dataclass
class VideoSegment:
    start_time: float
    end_time: float
    transcript: str = ""
    keyframe_path: str | None = None
    scene_description: str = ""


@dataclass
class VideoAnalysis:
    file_path: str
    file_name: str
    duration: float
    segments: list[VideoSegment] = field(default_factory=list)
    summary: str = ""
    keywords: list[str] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)
    conclusion: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    error: str | None = None

    @property
    def success(self) -> bool:
        return self.error is None and bool(self.summary)
