from dataclasses import dataclass
from pathlib import Path

_model_cache: dict = {}


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str


def transcribe(audio_path: str | Path, model_size: str = "small", language: str | None = None) -> list[TranscriptSegment]:
    from faster_whisper import WhisperModel

    if model_size not in _model_cache:
        _model_cache[model_size] = WhisperModel(model_size, device="cpu", compute_type="int8")

    model = _model_cache[model_size]
    lang = None if language in (None, "auto", "") else language

    segments, _ = model.transcribe(
        str(audio_path),
        language=lang,
        beam_size=5,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 500},
    )

    results = []
    for seg in segments:
        text = seg.text.strip()
        if text:
            results.append(TranscriptSegment(start=seg.start, end=seg.end, text=text))

    return results


def group_segments_by_duration(segments: list[TranscriptSegment], duration: int = 60) -> list[list[TranscriptSegment]]:
    if not segments:
        return []

    groups: list[list[TranscriptSegment]] = []
    current_group: list[TranscriptSegment] = []
    group_start = segments[0].start

    for seg in segments:
        current_group.append(seg)
        if seg.end - group_start >= duration:
            groups.append(current_group)
            current_group = []
            group_start = seg.end

    if current_group:
        groups.append(current_group)

    return groups
