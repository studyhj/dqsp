import time
import re
from pathlib import Path

from openai import OpenAI

from ..models.video import VideoSegment, VideoAnalysis
from ..models.config import ProcessingConfig
from .transcriber import TranscriptSegment
from .frame_extractor import KeyFrame


def _find_nearest_frame(timestamp: float, keyframes: list[KeyFrame]) -> KeyFrame | None:
    if not keyframes:
        return None
    return min(keyframes, key=lambda f: abs(f.timestamp - timestamp))


def _call_deepseek(client: OpenAI, model: str, prompt: str, retries: int = 5) -> str:
    for attempt in range(retries):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=512,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "rate" in err_str.lower():
                wait = 60
                m = re.search(r"(\d+)\s*s", err_str)
                if m:
                    wait = int(m.group(1)) + 5
                if attempt < retries - 1:
                    time.sleep(wait)
                    continue
            if attempt < retries - 1:
                time.sleep(5)
            else:
                raise
    return ""


def analyze_video(
    transcript_groups: list[list[TranscriptSegment]],
    keyframes: list[KeyFrame],
    video_file_name: str,
    duration: float,
    config: ProcessingConfig,
) -> VideoAnalysis:
    client = OpenAI(
        api_key=config.deepseek_api_key,
        base_url="https://api.deepseek.com",
    )

    segments: list[VideoSegment] = []
    segment_summaries: list[str] = []

    # Map 阶段：逐段分析
    for i, group in enumerate(transcript_groups):
        if not group:
            continue

        start = group[0].start
        end = group[-1].end
        text = " ".join(seg.text for seg in group).strip()

        prompt = f"""请分析以下视频片段（{_fmt(start)} - {_fmt(end)}）的内容：

转录文本：
{text if text else "（此段无语音）"}

请用中文简洁描述：
1. 这段视频的主要内容
2. 关键信息点（如有）

回答控制在150字以内。"""

        description = _call_deepseek(client, config.deepseek_model, prompt)
        time.sleep(1)

        seg = VideoSegment(
            start_time=start,
            end_time=end,
            transcript=text,
            keyframe_path=_find_nearest_frame((start + end) / 2, keyframes).image_path if keyframes else None,
            scene_description=description,
        )
        segments.append(seg)
        segment_summaries.append(f"[{_fmt(start)}-{_fmt(end)}] {description}")

    # Reduce 阶段：生成全局总结
    all_summaries = "\n\n".join(segment_summaries)
    global_prompt = f"""以下是视频《{video_file_name}》（时长 {_fmt(duration)}）各段内容的摘要：

{all_summaries}

请用中文生成一份完整的视频总结，包含：
1. 【总体概述】（200字以内）：视频的整体主题和核心内容
2. 【主要主题】：列出3-5个主要话题（每行一个，用"- "开头）
3. 【关键词】：提取8-10个关键词（用逗号分隔）
4. 【核心结论】（100字以内）：视频最重要的结论或收获

请严格按照以上格式输出。"""

    global_result = _call_deepseek(client, config.deepseek_model, global_prompt)
    summary, topics, keywords, conclusion = _parse_global_result(global_result)

    return VideoAnalysis(
        file_path="",
        file_name=video_file_name,
        duration=duration,
        segments=segments,
        summary=summary,
        keywords=keywords,
        topics=topics,
        conclusion=conclusion,
    )


def _fmt(seconds: float) -> str:
    s = int(seconds)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _parse_global_result(text: str) -> tuple[str, list[str], list[str], str]:
    summary = ""
    topics: list[str] = []
    keywords: list[str] = []
    conclusion = ""

    lines = text.strip().split("\n")
    current_section = None

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if "总体概述" in line:
            current_section = "summary"
        elif "主要主题" in line:
            current_section = "topics"
        elif "关键词" in line:
            current_section = "keywords"
            if "：" in line or ":" in line:
                kw_part = line.split("：", 1)[-1].split(":", 1)[-1].strip()
                if kw_part:
                    keywords = [k.strip() for k in kw_part.replace("，", ",").split(",") if k.strip()]
        elif "核心结论" in line:
            current_section = "conclusion"
        else:
            if current_section == "summary":
                summary += line + " "
            elif current_section == "topics" and line.startswith("-"):
                topics.append(line[1:].strip())
            elif current_section == "keywords" and not keywords:
                keywords = [k.strip() for k in line.replace("，", ",").split(",") if k.strip()]
            elif current_section == "conclusion":
                conclusion += line + " "

    if not summary:
        summary = text[:300]

    return summary.strip(), topics, keywords, conclusion.strip()
