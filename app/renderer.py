"""FFprobe inspection and single-pipe RGBA rawvideo + single overlay FFmpeg renderer.

Implements Constitution C1, C3, C4, C6 and Spec 001:
- Resolves ffmpeg / ffprobe strictly via app.runtime (bundled/local first).
- Probes display dimensions (respecting rotation), exact rational FPS (Fraction),
  duration, VFR detection, and audio codec compatibility.
- Streams unified-size RGBA frames over stdin (-f rawvideo -pix_fmt rgba) and applies
  EXACTLY ONE overlay=x:y filter in FFmpeg (never concat or chained overlays).
- Drains stderr continuously on a background thread to eliminate Windows pipe deadlocks.
- Outputs browser-compatible H.264 MP4 (-pix_fmt yuv420p -movflags +faststart).
"""

from __future__ import annotations

import atexit
from bisect import bisect_right
from collections import deque
from collections.abc import Callable
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import threading

from app.assets import normalize_asset_code
from app.models import CachedAsset, LayoutConfig, PreparedAssetCache, RenderResult, TimelineEvent, VideoInfo
from app.runtime import resolve_ffmpeg, resolve_ffprobe

ProgressCallback = Callable[[int, str], None]

# Audio codecs safe to stream-copy directly into browser-compatible MP4 containers.
_MP4_COPY_SAFE_AUDIO_CODECS = frozenset({"aac", "mp3"})

_ACTIVE_PROCS_LOCK = threading.Lock()
_ACTIVE_PROCS: set[subprocess.Popen] = set()


def terminate_active_ffmpeg_processes() -> None:
    """Terminate any running FFmpeg child processes on app shutdown to avoid orphan workers."""
    with _ACTIVE_PROCS_LOCK:
        procs = list(_ACTIVE_PROCS)
    for proc in procs:
        if proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass


atexit.register(terminate_active_ffmpeg_processes)


def _parse_fraction(value: str | None) -> Fraction | None:
    if not value or value in ("0/0", "N/A"):
        return None
    try:
        frac = Fraction(value)
        return frac if frac > 0 else None
    except (ValueError, ZeroDivisionError):
        return None


def _extract_rotation(video_stream: dict) -> int:
    tags = video_stream.get("tags") or {}
    if "rotate" in tags:
        try:
            return int(round(float(tags["rotate"]))) % 360
        except (TypeError, ValueError):
            pass

    for side_data in video_stream.get("side_data_list") or []:
        if "rotation" in side_data:
            try:
                return int(round(float(side_data["rotation"]))) % 360
            except (TypeError, ValueError):
                pass
    return 0


def probe_video(video_path: Path) -> VideoInfo:
    """Inspect source video metadata via project-local/bundled ffprobe."""
    ffprobe = resolve_ffprobe()
    if not ffprobe.available or ffprobe.path is None:
        raise RuntimeError("未找到 ffprobe 可执行文件，请检查项目 bin/ 目录或系统环境。")
    if not video_path.is_file():
        raise FileNotFoundError(f"源视频文件不存在：{video_path}")

    cmd = [
        str(ffprobe.path),
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    completed = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if completed.returncode != 0:
        raise RuntimeError(f"ffprobe 探测视频失败：{completed.stderr.strip()}")

    data = json.loads(completed.stdout)
    streams = data.get("streams") or []
    fmt = data.get("format") or {}

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video_stream is None:
        raise ValueError("上传的文件中未检测到有效视频画面轨。")

    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    raw_w = int(video_stream.get("width", 0))
    raw_h = int(video_stream.get("height", 0))
    if raw_w <= 0 or raw_h <= 0:
        raise ValueError("无法读取源视频分辨率。")

    rotation = _extract_rotation(video_stream)
    display_w, display_h = (raw_h, raw_w) if rotation in (90, 270) else (raw_w, raw_h)

    avg_fps = _parse_fraction(video_stream.get("avg_frame_rate"))
    r_fps = _parse_fraction(video_stream.get("r_frame_rate"))

    is_vfr = False
    if avg_fps and r_fps:
        diff_ratio = abs(avg_fps - r_fps) / max(avg_fps, r_fps)
        if diff_ratio > Fraction(1, 100):
            is_vfr = True
        fps = avg_fps if avg_fps <= Fraction(240, 1) else r_fps
    else:
        fps = avg_fps or r_fps or Fraction(30, 1)

    duration_sec: float | None = None
    for candidate in (video_stream.get("duration"), fmt.get("duration")):
        if candidate not in (None, "N/A"):
            try:
                parsed = float(candidate)
                if parsed > 0:
                    duration_sec = parsed
                    break
            except (TypeError, ValueError):
                continue

    if duration_sec is None:
        nb_frames = video_stream.get("nb_frames")
        if nb_frames and str(nb_frames).isdigit() and int(nb_frames) > 0:
            duration_sec = int(nb_frames) / float(fps)
        else:
            raise ValueError("无法识别源视频总时长，请尝试先转为常规 MP4 格式。")

    duration_ms = max(1, round(duration_sec * 1000))
    total_frames = max(1, int(round(Fraction(duration_ms, 1000) * fps)))

    return VideoInfo(
        width=display_w,
        height=display_h,
        fps=fps,
        duration_ms=duration_ms,
        total_frames=total_frames,
        has_audio=audio_stream is not None,
        audio_codec=str(audio_stream.get("codec_name")) if audio_stream else None,
        is_vfr=is_vfr,
        rotation=rotation,
    )


def _build_cumulative_durations(cache: PreparedAssetCache) -> dict[str, list[int]]:
    cumulative: dict[str, list[int]] = {}
    for key, asset in cache.assets.items():
        if asset.is_animated:
            running = 0
            points: list[int] = []
            for dur in asset.durations_ms:
                running += dur
                points.append(running)
            cumulative[key] = points
    return cumulative


def select_asset_frame(
    asset: CachedAsset,
    elapsed_ms: int,
    cumulative_durations: list[int] | None,
) -> bytes:
    """Deterministically pick the frame bytes for a static or looping GIF asset."""
    if not asset.is_animated or len(asset.frames) == 1 or asset.total_duration_ms <= 0:
        return asset.frames[0]

    loop_pos = max(0, elapsed_ms) % asset.total_duration_ms
    assert cumulative_durations is not None
    idx = bisect_right(cumulative_durations, loop_pos)
    if idx >= len(asset.frames):
        idx = len(asset.frames) - 1
    return asset.frames[idx]


def _drain_stderr(stream, buffer: deque[str]) -> None:
    try:
        for raw_line in iter(stream.readline, b""):
            line = raw_line.decode("utf-8", errors="replace").rstrip()
            if line:
                buffer.append(line)
    finally:
        try:
            stream.close()
        except OSError:
            pass


def render_overlay_video(
    video_path: Path,
    events: list[TimelineEvent],
    asset_cache: PreparedAssetCache,
    layout: LayoutConfig,
    output_path: Path,
    *,
    video_info: VideoInfo | None = None,
    on_progress: ProgressCallback | None = None,
) -> RenderResult:
    """Render timeline-driven overlays onto video_path using a single RGBA pipe + 1 overlay."""
    layout.validate()

    ffmpeg = resolve_ffmpeg()
    if not ffmpeg.available or ffmpeg.path is None:
        raise RuntimeError("未找到 ffmpeg 可执行文件，请检查项目 bin/ 目录或系统环境。")

    video_info = video_info or probe_video(video_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fps = video_info.fps
    fps_str = f"{fps.numerator}/{fps.denominator}"
    canvas_w = asset_cache.canvas_width
    canvas_h = asset_cache.canvas_height
    warnings = list(asset_cache.warnings)

    if video_info.is_vfr:
        warnings.append(
            f"检测到源视频为可变帧率（VFR），已自动按平均帧率（约 {float(fps):.2f} fps）对齐画面节奏。"
        )

    # Build a single-overlay filtergraph (Constitution C1).
    base_filters: list[str] = []
    if video_info.is_vfr:
        base_filters.append(f"fps={fps_str}")
    if video_info.width % 2 != 0 or video_info.height % 2 != 0:
        base_filters.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")

    if base_filters:
        base_chain = f"[0:v]{','.join(base_filters)}[base];[base][1:v]"
    else:
        base_chain = "[0:v][1:v]"

    filter_complex = (
        f"{base_chain}overlay=x={layout.x}:y={layout.y}:eof_action=pass,format=yuv420p[vout]"
    )

    cmd: list[str] = [
        str(ffmpeg.path),
        "-y",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-i",
        str(video_path),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        f"{canvas_w}x{canvas_h}",
        "-r",
        fps_str,
        "-i",
        "pipe:0",
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
    ]

    if video_info.has_audio:
        codec = (video_info.audio_codec or "").lower()
        cmd.extend(["-map", "0:a:0?"])
        if codec in _MP4_COPY_SAFE_AUDIO_CODECS:
            cmd.extend(["-c:a", "copy"])
        else:
            cmd.extend(["-c:a", "aac", "-b:a", "192k"])
            warnings.append(f"源视频音轨格式（{codec or '未知'}）不适合直接装入 MP4，已自动转为 AAC 音频。")
    else:
        cmd.append("-an")

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )

    stderr_lines: deque[str] = deque(maxlen=80)
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    with _ACTIVE_PROCS_LOCK:
        _ACTIVE_PROCS.add(proc)
    assert proc.stdin is not None and proc.stderr is not None

    stderr_thread = threading.Thread(
        target=_drain_stderr,
        args=(proc.stderr, stderr_lines),
        daemon=True,
    )
    stderr_thread.start()

    cumulative_map = _build_cumulative_durations(asset_cache)
    # Normalize any open-ended trailing single-timestamp segment to video_info.duration_ms.
    normalized_events = [
        TimelineEvent(
            index=ev.index,
            start_ms=ev.start_ms,
            end_ms=video_info.duration_ms if ev.end_ms is None else ev.end_ms,
            code=ev.code,
        )
        for ev in events
        if (ev.end_ms is None and ev.start_ms < video_info.duration_ms)
        or (ev.end_ms is not None and ev.end_ms > ev.start_ms)
    ]
    sorted_events = sorted(normalized_events, key=lambda e: (e.start_ms, e.end_ms or 0))
    total_frames = video_info.total_frames
    empty_frame = asset_cache.empty_frame

    seg_idx = 0
    num_events = len(sorted_events)
    last_reported = -1
    broken_pipe = False

    try:
        try:
            for frame_idx in range(total_frames):
                t_ms = int((Fraction(frame_idx, 1) * 1000) / fps)

                while seg_idx < num_events and sorted_events[seg_idx].end_ms <= t_ms:
                    seg_idx += 1

                frame_bytes = empty_frame
                if seg_idx < num_events:
                    seg = sorted_events[seg_idx]
                    if seg.start_ms <= t_ms < seg.end_ms:
                        norm_code = normalize_asset_code(seg.code)
                        cached = asset_cache.assets.get(norm_code)
                        if cached is not None:
                            elapsed_ms = t_ms - seg.start_ms
                            frame_bytes = select_asset_frame(
                                cached,
                                elapsed_ms=elapsed_ms,
                                cumulative_durations=cumulative_map.get(norm_code),
                            )

                try:
                    proc.stdin.write(frame_bytes)
                except BrokenPipeError:
                    broken_pipe = True
                    break

                if on_progress is not None:
                    pct = int(((frame_idx + 1) * 100) / total_frames)
                    if pct >= last_reported + 2 or frame_idx + 1 == total_frames:
                        last_reported = pct
                        on_progress(pct, f"正在合成视频帧（{frame_idx + 1}/{total_frames}）")
        finally:
            try:
                proc.stdin.flush()
            except OSError:
                pass
            try:
                proc.stdin.close()
            except OSError:
                pass

        return_code = proc.wait()
        stderr_thread.join(timeout=5.0)
    finally:
        with _ACTIVE_PROCS_LOCK:
            _ACTIVE_PROCS.discard(proc)

    if return_code != 0:
        tail = "\n".join(list(stderr_lines)[-15:])
        raise RuntimeError(f"FFmpeg 合成失败（退出码 {return_code}）：\n{tail or '无详细日志'}")

    if broken_pipe and not output_path.is_file():
        raise RuntimeError("视频管道意外中断，未能生成输出文件。")

    return RenderResult(
        output_path=output_path,
        duration_ms=video_info.duration_ms,
        total_frames=total_frames,
        canvas_size=(canvas_w, canvas_h),
        missing_codes=list(asset_cache.missing_codes),
        warnings=warnings,
    )
