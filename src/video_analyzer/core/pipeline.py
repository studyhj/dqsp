from pathlib import Path
from typing import Generator

from ..models.video import VideoAnalysis
from ..models.config import ProcessingConfig
from ..utils.file_utils import get_file_md5, create_temp_dir, cleanup_temp_dir, format_duration
from ..utils.progress import ProgressTracker
from .scanner import scan_folder
from .audio_extractor import extract_audio
from .transcriber import transcribe, group_segments_by_duration
from .frame_extractor import extract_keyframes
from .analyzer import analyze_video
from .reporter import generate_report, generate_combined_report


def run_pipeline(
    folder_path: str,
    config: ProcessingConfig,
    template_dir: str | Path,
) -> Generator[tuple[str, float, VideoAnalysis | None], None, None]:
    """
    生成器，每步 yield (log_message, progress_0_to_1, analysis_or_None)
    """
    # 1. 扫描视频
    yield "🔍 扫描视频文件中...", 0.0, None
    try:
        videos = scan_folder(folder_path)
    except ValueError as e:
        yield f"❌ {e}", 1.0, None
        return

    if not videos:
        yield "⚠️ 文件夹中未找到视频文件", 1.0, None
        return

    yield f"✅ 找到 {len(videos)} 个视频文件", 0.02, None

    output_dir = Path(config.output_dir)
    temp_dir = create_temp_dir(output_dir)
    tracker = ProgressTracker(output_dir)
    analyses: list[VideoAnalysis] = []

    total = len(videos)
    for idx, video in enumerate(videos):
        base_progress = idx / total
        step_size = 1.0 / total

        yield f"\n{'='*40}\n📹 处理第 {idx+1}/{total} 个：{video.name}（{format_duration(video.duration)}）", base_progress + step_size * 0.0, None

        # 断点续传检查
        md5 = get_file_md5(video.path)
        if tracker.is_done(md5):
            yield f"⏭️ {video.name} 已处理过，跳过", base_progress + step_size * 0.1, None
            continue

        video_temp = temp_dir / video.path.stem
        video_temp.mkdir(exist_ok=True)

        try:
            # 2. 提取音频
            yield f"  🎵 提取音频...", base_progress + step_size * 0.1, None
            audio_path = extract_audio(video.path, video_temp)

            # 3. 语音转文字
            yield f"  📝 语音转文字（模型: {config.whisper_model}）...", base_progress + step_size * 0.25, None
            lang = None if config.language == "auto" else config.language
            segments = transcribe(audio_path, model_size=config.whisper_model, language=lang)
            total_text = " ".join(s.text for s in segments)
            yield f"  ✅ 转录完成，共 {len(segments)} 段，约 {len(total_text)} 字", base_progress + step_size * 0.45, None

            # 4. 提取关键帧
            yield f"  🖼️ 提取关键帧...", base_progress + step_size * 0.5, None
            keyframes = extract_keyframes(video.path, video_temp / "frames", max_frames=config.max_keyframes)
            yield f"  ✅ 提取到 {len(keyframes)} 个关键帧", base_progress + step_size * 0.6, None

            # 5. Gemini 分析
            yield f"  🤖 AI 分析中（Gemini）...", base_progress + step_size * 0.65, None
            groups = group_segments_by_duration(segments, config.segment_duration)
            if not groups:
                groups = [[]]  # 没有语音也要生成总结

            analysis = analyze_video(
                transcript_groups=groups,
                keyframes=keyframes,
                video_file_name=video.name,
                duration=video.duration,
                config=config,
            )
            analysis.file_path = str(video.path)

            # 6. 生成报告
            yield f"  📄 生成报告...", base_progress + step_size * 0.9, None
            report_path = generate_report(analysis, output_dir, template_dir)
            yield f"  ✅ 报告已保存：{report_path.name}", base_progress + step_size * 0.95, None

            analyses.append(analysis)
            tracker.mark_done(md5, video.name)
            yield f"✅ {video.name} 分析完成", base_progress + step_size, analysis

        except Exception as e:
            err_analysis = VideoAnalysis(
                file_path=str(video.path),
                file_name=video.name,
                duration=video.duration,
                error=str(e),
            )
            analyses.append(err_analysis)
            yield f"❌ {video.name} 处理失败：{e}", base_progress + step_size, err_analysis

        finally:
            cleanup_temp_dir(video_temp)

    # 7. 汇总报告
    if len(analyses) > 1:
        combined = generate_combined_report(
            [a for a in analyses if a.success],
            output_dir
        )
        yield f"\n📊 汇总报告已保存：{combined.name}", 0.99, None

    yield f"\n🎉 全部处理完成！报告保存在：{output_dir}", 1.0, None
