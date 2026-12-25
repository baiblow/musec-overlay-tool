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
import math
from pathlib import Path
import subprocess
import sys
import threading

from app.assets import normalize_asset_code
from app.models import CachedAsset, LayoutConfig, PreparedAssetCache, RenderResult, TimelineEvent, VideoInfo
from app.runtime import resolve_ffmpeg, resolve_ffprobe

ProgressCallback = Callable[[int, str], None]

# Audio codecs safe to stream-copy directly into browser-compatible MP4 containers.
_MP4_COPY_SAFE_AUDIO_CODECS = frozenset({"aac", "mp3"})
_MAX_REASONABLE_FPS = Fraction(240, 1)
_DEFAULT_FALLBACK_FPS = Fraction(30, 1)
_FFPROBE_TIMEOUT_SECONDS = 30

_ACTIVE_PROCS_LOCK = threading.Lock()
_ACTIVE_PROCS: set[subprocess.Popen] = set()


def _hidden_subprocess_kwargs() -> dict[str, object]:
    """Suppress console window flashes when spawning ffmpeg/ffprobe under Windows GUI builds."""
    if sys.platform != "win32":
        return {}
    kwargs: dict[str, object] = {}
    create_no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    kwargs["creationflags"] = create_no_window
    startupinfo_cls = getattr(subprocess, "STARTUPINFO", None)
    startf_use_showwindow = getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
    sw_hide = getattr(subprocess, "SW_HIDE", 0)
    if startupinfo_cls is not None and startf_use_showwindow:
        si = startupinfo_cls()
        si.dwFlags |= startf_use_showwindow
        si.wShowWindow = sw_hide
        kwargs["startupinfo"] = si
    return kwargs


def register_active_ffmpeg_process(proc: subprocess.Popen) -> None:
    """Track a spawned FFmpeg process so app shutdown terminates orphan workers cleanly."""
    with _ACTIVE_PROCS_LOCK:
        _ACTIVE_PROCS.add(proc)


def unregister_active_ffmpeg_process(proc: subprocess.Popen) -> None:
    """Remove a finished FFmpeg process from the global active-process registry."""
    with _ACTIVE_PROCS_LOCK:
        _ACTIVE_PROCS.discard(proc)


def terminate_ffmpeg_process(proc: subprocess.Popen) -> None:
    """Terminate a single FFmpeg child process safely without affecting parallel tasks."""
    if proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


def terminate_active_ffmpeg_processes() -> None:
    """Terminate any running FFmpeg child processes on app shutdown to avoid orphan workers."""
    with _ACTIVE_PROCS_LOCK:
        procs = list(_ACTIVE_PROCS)
    for proc in procs:
        terminate_ffmpeg_process(proc)


atexit.register(terminate_active_ffmpeg_processes)


def _parse_fraction(value: str | None) -> Fraction | None:
    if not value or value in ("0/0", "N/A"):
        return None
    try:
        frac = Fraction(value)
        return frac if frac > 0 else None
    except (ValueError, ZeroDivisionError):
        return None


def _parse_optional_float(value: object) -> float | None:
    if value in (None, "", "N/A"):
        return None
    try:
        parsed = float(value)  # type: ignore[arg-type]
        return parsed if math.isfinite(parsed) else None
    except (TypeError, ValueError):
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


_STILL_IMAGE_CODECS = frozenset({"mjpeg", "png", "bmp", "webp", "gif", "tiff"})


def _select_primary_video_stream(streams: list[dict]) -> dict | None:
    """Pick the primary video stream, skipping embedded cover art (attached_pic/still/non-default image streams)."""
    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    if not video_streams:
        return None
    if len(video_streams) == 1:
        return video_streams[0]

    def _flag(disp: dict, key: str) -> int:
        try:
            return 1 if int(disp.get(key) or 0) == 1 else 0
        except (TypeError, ValueError):
            return 0

    def _rank(item: tuple[int, dict]) -> tuple[int, int, int, int]:
        pos, stream = item
        disp = stream.get("disposition") or {}
        is_non_main = (
            _flag(disp, "attached_pic")
            or _flag(disp, "timed_thumbnails")
            or _flag(disp, "still_image")
        )
        is_not_default = 0 if _flag(disp, "default") else 1
        codec = str(stream.get("codec_name") or "").lower()
        is_still_codec = 1 if codec in _STILL_IMAGE_CODECS else 0
        return (is_non_main, is_not_default, is_still_codec, pos)

    return min(enumerate(video_streams), key=_rank)[1]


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
    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=_FFPROBE_TIMEOUT_SECONDS,
            **_hidden_subprocess_kwargs(),
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"探测源视频信息超时（超过 {_FFPROBE_TIMEOUT_SECONDS} 秒），请检查视频文件是否损坏或所在磁盘是否响应过慢。"
        ) from exc
    if completed.returncode != 0:
        raise RuntimeError(f"ffprobe 探测视频失败：{completed.stderr.strip()}")

    data = json.loads(completed.stdout)
    streams = data.get("streams") or []
    fmt = data.get("format") or {}

    video_stream = _select_primary_video_stream(streams)
    if video_stream is None:
        raise ValueError("上传的文件中未检测到有效视频画面轨。")

    raw_stream_idx = video_stream.get("index")
    try:
        video_stream_index = int(raw_stream_idx) if raw_stream_idx is not None else None
    except (TypeError, ValueError):
        video_stream_index = None

    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    raw_w = int(video_stream.get("width", 0))
    raw_h = int(video_stream.get("height", 0))
    if raw_w <= 0 or raw_h <= 0:
        raise ValueError("无法读取源视频分辨率。")

    rotation = _extract_rotation(video_stream)
    display_w, display_h = (raw_h, raw_w) if rotation in (90, 270) else (raw_w, raw_h)

    avg_fps = _parse_fraction(video_stream.get("avg_frame_rate"))
    r_fps = _parse_fraction(video_stream.get("r_frame_rate"))
    valid_avg = avg_fps if (avg_fps and avg_fps <= _MAX_REASONABLE_FPS) else None
    valid_r = r_fps if (r_fps and r_fps <= _MAX_REASONABLE_FPS) else None

    is_vfr = False
    fps: Fraction | None
    if valid_avg and valid_r:
        diff_ratio = abs(valid_avg - valid_r) / max(valid_avg, valid_r)
        if diff_ratio > Fraction(1, 100):
            is_vfr = True
        fps = valid_avg
    elif valid_avg:
        fps = valid_avg
        if r_fps is not None:
            is_vfr = True
    elif valid_r:
        fps = valid_r
        if avg_fps is not None:
            is_vfr = True
    else:
        fps = None
        is_vfr = True

    fmt_start = _parse_optional_float(fmt.get("start_time"))
    v_start = _parse_optional_float(video_stream.get("start_time"))
    a_start = _parse_optional_float(audio_stream.get("start_time")) if audio_stream else None
    base_start = fmt_start if fmt_start is not None else a_start
    video_start_offset_sec = (
        max(0.0, v_start - base_start) if (v_start is not None and base_start is not None) else 0.0
    )

    v_stream_dur = _parse_optional_float(video_stream.get("duration"))
    fmt_dur = _parse_optional_float(fmt.get("duration"))
    a_stream_dur = _parse_optional_float(audio_stream.get("duration")) if audio_stream else None

    duration_sec: float | None = None
    if v_stream_dur is not None and v_stream_dur > 0:
        duration_sec = v_stream_dur
    elif fmt_dur is not None and fmt_dur > 0:
        # When video stream lacks per-stream duration (e.g. MKV) and starts later than audio/container,
        # subtract the relative start offset so we estimate actual video duration instead of end PTS.
        adjusted = fmt_dur - video_start_offset_sec if video_start_offset_sec > 0.005 else fmt_dur
        duration_sec = adjusted if adjusted > 0 else fmt_dur

    nb_frames_raw = video_stream.get("nb_frames")
    nb_frames = int(nb_frames_raw) if (nb_frames_raw and str(nb_frames_raw).isdigit() and int(nb_frames_raw) > 0) else None

    if fps is None:
        if nb_frames is not None and duration_sec is not None and duration_sec > 0:
            est = Fraction(nb_frames / duration_sec).limit_denominator(1001)
            fps = est if (est > 0 and est <= _MAX_REASONABLE_FPS) else _DEFAULT_FALLBACK_FPS
        else:
            fps = _DEFAULT_FALLBACK_FPS

    if duration_sec is None:
        if nb_frames is not None:
            duration_sec = nb_frames / float(fps)
        else:
            raise ValueError("无法识别源视频总时长，请尝试先转为常规 MP4 格式。")

    duration_ms = max(1, round(duration_sec * 1000))
    total_frames = max(1, int(round(Fraction(duration_ms, 1000) * fps)))
    audio_duration_ms = max(1, round(a_stream_dur * 1000)) if (a_stream_dur is not None and a_stream_dur > 0) else None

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
        video_start_offset_sec=video_start_offset_sec,
        audio_duration_ms=audio_duration_ms,
        video_stream_index=video_stream_index,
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

    has_pts_offset = video_info.video_start_offset_sec > 0.005
    if has_pts_offset:
        warnings.append(
            f"检测到源视频画面起点晚于容器/音频起点约 {video_info.video_start_offset_sec:.2f} 秒，已自动归零对齐贴图与音画节奏。"
        )

    # Build a single-overlay filtergraph (Constitution C1), explicitly selecting the main video stream.
    video_in_label = f"[0:{video_info.video_stream_index}]" if video_info.video_stream_index is not None else "[0:v:0]"
    base_filters: list[str] = []
    if has_pts_offset:
        base_filters.append("setpts=PTS-STARTPTS")
    if video_info.is_vfr:
        base_filters.append(f"fps={fps_str}")
    if video_info.width % 2 != 0 or video_info.height % 2 != 0:
        base_filters.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")

    if base_filters:
        base_chain = f"{video_in_label}{','.join(base_filters)}[base];[base][1:v]"
    else:
        base_chain = f"{video_in_label}[1:v]"

    filter_parts = [
        f"{base_chain}overlay=x={layout.x}:y={layout.y}:eof_action=repeat,format=yuv420p[vout]"
    ]
    target_dur_sec = video_info.duration_ms / 1000.0
    filter_audio = video_info.has_audio and has_pts_offset
    if filter_audio:
        offset_sec = video_info.video_start_offset_sec
        offset_ms = int(round(offset_sec * 1000))
        # Explicitly cap audio upper bound with atrim so we never need -shortest (which would truncate
        # the full video whenever the trimmed audio happens to be shorter than video duration).
        if video_info.audio_duration_ms is None or video_info.audio_duration_ms > offset_ms + 50:
            filter_parts.append(
                f"[0:a:0]atrim=start={offset_sec:.6f}:end={offset_sec + target_dur_sec:.6f},asetpts=PTS-STARTPTS[aout]"
            )
        else:
            filter_parts.append(
                f"[0:a:0]atrim=end={target_dur_sec:.6f},asetpts=PTS-STARTPTS[aout]"
            )

    filter_complex = ";".join(filter_parts)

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

    use_shortest = False
    output_max_duration_sec: float | None = None
    if video_info.has_audio:
        if filter_audio:
            cmd.extend(["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"])
            use_shortest = False
        else:
            codec = (video_info.audio_codec or "").lower()
            cmd.extend(["-map", "0:a:0?"])
            if codec in _MP4_COPY_SAFE_AUDIO_CODECS:
                cmd.extend(["-c:a", "copy"])
            else:
                cmd.extend(["-c:a", "aac", "-b:a", "192k"])
                warnings.append(f"源视频音轨格式（{codec or '未知'}）不适合直接装入 MP4，已自动转为 AAC 音频。")
            if video_info.audio_duration_ms is not None:
                # Trim only when audio is at least as long as video; never cut video for shorter audio.
                use_shortest = (video_info.audio_duration_ms + 50) >= video_info.duration_ms
            else:
                # Unknown per-stream audio duration (e.g. MKV): cap output length instead of -shortest
                # so long audio cannot extend tail while short audio cannot truncate video.
                frame_pad_sec = max(0.05, float(Fraction(1, 1) / fps))
                output_max_duration_sec = target_dur_sec + frame_pad_sec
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
        ]
    )
    if use_shortest:
        cmd.append("-shortest")
    elif output_max_duration_sec is not None:
        cmd.extend(["-t", f"{output_max_duration_sec:.6f}"])
    cmd.append(str(output_path))

    stderr_lines: deque[str] = deque(maxlen=80)
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        **_hidden_subprocess_kwargs(),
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
    last_frame_is_empty = True
    last_active_end_ms: int | None = None

    try:
        try:
            for frame_idx in range(total_frames):
                t_ms = int((Fraction(frame_idx, 1) * 1000) / fps)

                while seg_idx < num_events and sorted_events[seg_idx].end_ms <= t_ms:
                    seg_idx += 1

                frame_bytes = empty_frame
                active_end_ms: int | None = None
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
                            active_end_ms = seg.end_ms

                last_frame_is_empty = frame_bytes is empty_frame
                last_active_end_ms = active_end_ms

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

            # With eof_action=repeat, stickers extending to duration_ms stay held cleanly on any extra
            # tail frames; if the final visible sticker ended strictly before duration_ms, append one
            # transparent frame so extra video frames don't keep a stale overlay.
            if (
                not broken_pipe
                and not last_frame_is_empty
                and last_active_end_ms is not None
                and last_active_end_ms < video_info.duration_ms
            ):
                try:
                    proc.stdin.write(empty_frame)
                except BrokenPipeError:
                    broken_pipe = True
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
