"""Thin FastAPI application layer (Constitution C6).

All video/SRT/asset processing logic lives in pure-Python modules; this module only
handles HTTP endpoints, safe upload streaming, static asset serving, and serialization.
"""

from __future__ import annotations

from collections.abc import Callable
import hashlib
import json
import math
import mimetypes
from pathlib import Path
import shutil
import threading
from typing import Literal
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.assets import (
    SUPPORTED_ASSET_EXTENSIONS,
    normalize_asset_code,
)
from app.jobs import JobManager
from app.models import (
    LayoutConfig,
    PitchDetectConfig,
    PitchTaskRecord,
    VideoClipSegment,
    VideoEditPlan,
    VideoSession,
)
from app.pitch_detector import PitchDetectError
from app.runtime import (
    get_web_dir,
    get_work_root,
    is_frozen,
    resolve_ffmpeg,
    resolve_ffprobe,
)
from app.srt_parser import parse_srt_bytes


def _safe_filename(filename: str | None, fallback: str) -> str:
    """Strip any directory components from an uploaded filename to prevent path traversal."""
    if not filename:
        return fallback
    cleaned = Path(filename.replace("\\", "/")).name.strip()
    if not cleaned or cleaned in (".", ".."):
        return fallback
    return cleaned


def _save_upload_file(upload: StarletteUploadFile, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as out:
        shutil.copyfileobj(upload.file, out, length=1024 * 1024)


def _save_upload_file_with_sha256(upload: StarletteUploadFile, target: Path) -> str:
    """Stream an upload to disk while computing its SHA-256 digest in one pass."""
    target.parent.mkdir(parents=True, exist_ok=True)
    hasher = hashlib.sha256()
    with target.open("wb") as out:
        while True:
            chunk = upload.file.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
            out.write(chunk)
    return hasher.hexdigest()


_LOCAL_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def _verify_local_shutdown_origin(request: Request) -> None:
    """Reject cross-site browser requests to /api/shutdown while allowing same-origin & local CLI calls."""
    sec_fetch_site = (request.headers.get("sec-fetch-site") or "").strip().lower()
    if sec_fetch_site and sec_fetch_site not in ("same-origin", "none"):
        raise HTTPException(status_code=403, detail="拒绝来自外部站点的跨站关服请求。")

    req_host = (request.headers.get("host") or "").strip().lower()
    origin = (request.headers.get("origin") or "").strip()
    referer = (request.headers.get("referer") or "").strip()
    source_url = origin or referer
    if not source_url:
        return
    if origin.lower() == "null":
        raise HTTPException(status_code=403, detail="拒绝无效来源的关服请求。")
    parsed = urlparse(source_url)
    host_only = (parsed.hostname or "").lower()
    netloc = (parsed.netloc or "").lower()
    if parsed.scheme not in ("http", "https") or host_only not in _LOCAL_LOOPBACK_HOSTS:
        raise HTTPException(status_code=403, detail="拒绝非本机来源的关服请求。")
    if req_host and netloc != req_host:
        raise HTTPException(status_code=403, detail="拒绝不同端口或跨源页面的关服请求。")


def _parse_int(raw: str | None, field_label: str, default: int = 0) -> int:
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"{field_label}必须是整数，收到：{raw}") from exc


def _parse_optional_int(raw: str | None, field_label: str = "像素尺寸") -> int | None:
    if raw is None or raw.strip() == "":
        return None
    try:
        return int(raw.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"{field_label}必须是整数，收到：{raw}") from exc


def _parse_float(raw: str | None, field_label: str, default: float = 1.0) -> float:
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"{field_label}必须是数字，收到：{raw}") from exc
    if not math.isfinite(value):
        raise HTTPException(status_code=400, detail=f"{field_label}必须是有限数字，收到：{raw}")
    return value


def _parse_bool_flag(raw: object) -> bool:
    if not isinstance(raw, str):
        return False
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _parse_excluded_codes(raw: object) -> set[str]:
    if not isinstance(raw, str) or not raw.strip():
        return set()
    stripped = raw.strip()
    if stripped.startswith("["):
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return {normalize_asset_code(str(item)) for item in parsed if str(item).strip()}
        except ValueError:
            pass
    return {normalize_asset_code(part) for part in stripped.split(",") if part.strip()}


def _save_uploaded_assets_dedup(uploaded_assets: list[StarletteUploadFile], target_dir: Path) -> None:
    """Write uploaded asset files into target_dir with O(1) same-stem replacement."""
    target_dir.mkdir(parents=True, exist_ok=True)
    written_by_stem: dict[str, Path] = {}
    for idx, item in enumerate(uploaded_assets):
        safe_name = _safe_filename(item.filename, f"asset_{idx}")
        if Path(safe_name).suffix.lower() not in SUPPORTED_ASSET_EXTENSIONS:
            continue
        norm_stem = normalize_asset_code(Path(safe_name).stem)
        if not norm_stem:
            continue
        prev = written_by_stem.get(norm_stem)
        dest = target_dir / safe_name
        if prev is not None and prev != dest:
            prev.unlink(missing_ok=True)
        _save_upload_file(item, dest)
        written_by_stem[norm_stem] = dest


def _parse_optional_json_int(value: object, field_label: str) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise HTTPException(status_code=400, detail=f"{field_label}必须是整数。")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer():
            raise HTTPException(status_code=400, detail=f"{field_label}必须是整数。")
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"{field_label}必须是整数。") from exc
    raise HTTPException(status_code=400, detail=f"{field_label}必须是整数。")


def _parse_optional_json_float(value: object, field_label: str) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise HTTPException(status_code=400, detail=f"{field_label}必须是数字。")
    try:
        parsed = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"{field_label}必须是数字。") from exc
    if not math.isfinite(parsed):
        raise HTTPException(status_code=400, detail=f"{field_label}必须是有限数字。")
    return parsed


def _parse_video_edit_plan(raw_value: object) -> VideoEditPlan | None:
    """Parse and validate optional non-destructive VideoEditPlan from JSON string or dict."""
    if raw_value is None:
        return None
    if isinstance(raw_value, str):
        stripped = raw_value.strip()
        if not stripped:
            return None
        try:
            obj = json.loads(stripped)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="视频剪辑参数 JSON 格式无效。") from exc
    elif isinstance(raw_value, dict):
        obj = raw_value
    else:
        raise HTTPException(status_code=400, detail="视频剪辑参数格式无效。")

    if not isinstance(obj, dict):
        raise HTTPException(status_code=400, detail="视频剪辑参数必须是对象。")

    raw_clips = obj.get("clips")
    if not isinstance(raw_clips, list) or not raw_clips:
        raise HTTPException(status_code=400, detail="剪辑方案必须至少包含 1 个保留视频片段。")

    clips: list[VideoClipSegment] = []
    for idx, item in enumerate(raw_clips):
        if not isinstance(item, dict):
            raise HTTPException(status_code=400, detail=f"第 {idx + 1} 段剪辑片段格式无效。")
        start_ms = _parse_optional_json_int(item.get("source_start_ms", item.get("sourceStartMs")), "片段开始时间")
        end_ms = _parse_optional_json_int(item.get("source_end_ms", item.get("sourceEndMs")), "片段结束时间")
        if start_ms is None or end_ms is None:
            raise HTTPException(status_code=400, detail=f"第 {idx + 1} 段剪辑片段缺少起止时间。")
        clip_id = str(item.get("clip_id") or item.get("id") or f"clip_{idx + 1}").strip() or f"clip_{idx + 1}"
        clips.append(VideoClipSegment(clip_id=clip_id, source_start_ms=start_ms, source_end_ms=end_ms))

    vol_raw = _parse_optional_json_float(obj.get("audio_volume", obj.get("volume")), "音量增益")
    fade_in_raw = _parse_optional_json_int(obj.get("fade_in_ms", obj.get("fadeInMs")), "片头淡入")
    fade_out_raw = _parse_optional_json_int(obj.get("fade_out_ms", obj.get("fadeOutMs")), "片尾淡出")
    declick_raw = _parse_optional_json_int(obj.get("seam_declick_ms", obj.get("seamDeclickMs")), "接缝防爆音")
    muted_raw = obj.get("audio_muted", obj.get("muted", False))

    plan = VideoEditPlan(
        clips=tuple(clips),
        audio_volume=vol_raw if vol_raw is not None else 1.0,
        audio_muted=bool(muted_raw),
        fade_in_ms=fade_in_raw if fade_in_raw is not None else 0,
        fade_out_ms=fade_out_raw if fade_out_raw is not None else 0,
        seam_declick_ms=declick_raw if declick_raw is not None else 8,
    )
    try:
        plan.validate()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"剪辑参数有误：{exc}") from exc
    return plan


def _serialize_pitch_task(record: PitchTaskRecord) -> dict:
    payload: dict[str, object] = {
        "task_id": record.task_id,
        "video_id": record.video_id,
        "status": record.status,
        "progress": record.progress,
        "stage_text": record.stage_text,
        "error": record.error,
    }
    if record.result is not None:
        payload["events"] = [
            {
                "index": ev.index,
                "start_ms": ev.start_ms,
                "end_ms": ev.end_ms,
                "code": ev.code,
                "explicit_end": ev.explicit_end,
            }
            for ev in record.result.events
        ]
        payload["lrc_text"] = record.result.lrc_text
        payload["warnings"] = list(record.result.warnings)
        payload["stats"] = dict(record.result.stats)
    return payload


def _serialize_video_session(session: VideoSession) -> dict:
    return {
        "video_id": session.video_id,
        "filename": session.filename,
        "width": session.info.width,
        "height": session.info.height,
        "fps": round(float(session.info.fps), 3),
        "duration_ms": session.info.duration_ms,
        "has_audio": session.info.has_audio,
        "rotation": session.info.rotation,
        "source_kind": session.source_kind,
        "stream_url": f"/api/videos/{session.video_id}/stream",
    }


def create_app(
    job_manager: JobManager | None = None,
    *,
    shutdown_callback: Callable[[], None] | None = None,
    can_shutdown: Callable[[], bool] | bool | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title="通用视频素材贴图合成工具",
        version="0.3.0",
    )
    app.state.job_manager = job_manager or JobManager()

    def _is_shutdown_enabled() -> bool:
        if shutdown_callback is None:
            return False
        if callable(can_shutdown):
            return bool(can_shutdown())
        if can_shutdown is not None:
            return bool(can_shutdown)
        return True

    web_dir = get_web_dir()
    if web_dir.is_dir():
        app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        index_path = get_web_dir() / "index.html"
        if not index_path.is_file():
            raise HTTPException(status_code=404, detail="前端页面 web/index.html 未找到")
        return FileResponse(index_path)

    @app.get("/api/health")
    def health_check() -> JSONResponse:
        ffmpeg = resolve_ffmpeg()
        ffprobe = resolve_ffprobe()
        return JSONResponse(
            {
                "status": "ok" if (ffmpeg.available and ffprobe.available) else "degraded",
                "mode": "packaged" if is_frozen() else "development",
                "ffmpeg": {
                    "available": ffmpeg.available,
                    "source": ffmpeg.source,
                },
                "ffprobe": {
                    "available": ffprobe.available,
                    "source": ffprobe.source,
                },
                "work_root": str(get_work_root()),
                "pipeline_ready": ffmpeg.available and ffprobe.available,
                "can_shutdown": _is_shutdown_enabled(),
            }
        )

    @app.post("/api/shutdown")
    def request_shutdown(request: Request) -> JSONResponse:
        if not _is_shutdown_enabled() or shutdown_callback is None:
            raise HTTPException(status_code=403, detail="当前运行模式未开启网页关闭服务功能。")
        _verify_local_shutdown_origin(request)
        timer = threading.Timer(0.15, shutdown_callback)
        timer.daemon = True
        timer.start()
        return JSONResponse({"shutting_down": True})

    @app.post("/api/videos")
    async def upload_session_video(request: Request) -> JSONResponse:
        form = await request.form()
        try:
            video_item = form.get("video")
            if not isinstance(video_item, StarletteUploadFile) or not video_item.filename:
                raise HTTPException(status_code=400, detail="请先选择一个源视频文件。")

            manager: JobManager = app.state.job_manager
            safe_name = _safe_filename(video_item.filename, "source.mp4")
            video_id, video_path = manager.allocate_video_path(safe_name)
            try:
                content_hash = _save_upload_file_with_sha256(video_item, video_path)
                session = manager.register_video_session(
                    video_id,
                    safe_name,
                    video_path,
                    content_hash=content_hash,
                )
            except Exception as exc:
                shutil.rmtree(video_path.parent, ignore_errors=True)
                raise HTTPException(status_code=400, detail=f"读取源视频失败：{exc}") from exc

            return JSONResponse(
                {
                    **_serialize_video_session(session),
                    "recent_videos": manager.list_recent_videos(),
                }
            )
        finally:
            await form.close()

    @app.get("/api/recent-videos")
    def list_recent_videos_endpoint() -> JSONResponse:
        manager: JobManager = app.state.job_manager
        return JSONResponse({"videos": manager.list_recent_videos()})

    @app.post("/api/recent-videos/{video_id}/activate")
    def activate_recent_video_endpoint(video_id: str) -> JSONResponse:
        manager: JobManager = app.state.job_manager
        try:
            session = manager.activate_recent_video(video_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"重新读取历史视频失败：{exc}") from exc
        if session is None:
            return JSONResponse(
                status_code=404,
                content={
                    "detail": "该历史视频原文件已移动或被删除，已从历史记录中移除。",
                    "error_code": "recent_video_missing",
                    "videos": manager.list_recent_videos(),
                },
            )
        return JSONResponse(
            {
                **_serialize_video_session(session),
                "recent_videos": manager.list_recent_videos(),
            }
        )

    @app.delete("/api/recent-videos/{video_id}")
    def remove_recent_video_endpoint(video_id: str) -> JSONResponse:
        manager: JobManager = app.state.job_manager
        removed = manager.remove_recent_video(video_id)
        return JSONResponse({"removed": removed, "videos": manager.list_recent_videos()})

    @app.delete("/api/recent-videos")
    def clear_recent_videos_endpoint(keep_video_id: str | None = None) -> JSONResponse:
        manager: JobManager = app.state.job_manager
        cleared = manager.clear_recent_videos(keep_video_id=keep_video_id)
        return JSONResponse({"cleared": cleared, "videos": manager.list_recent_videos()})

    @app.get("/api/videos/{video_id}/stream")
    def stream_session_video(video_id: str) -> FileResponse:
        manager: JobManager = app.state.job_manager
        session = manager.get_video_session(video_id)
        if session is None:
            raise HTTPException(status_code=404, detail="源视频会话已过期，请重新选择视频。")
        mime, _ = mimetypes.guess_type(str(session.path))
        return FileResponse(path=session.path, media_type=mime or "video/mp4")

    @app.get("/api/videos/{video_id}/waveform")
    def get_video_waveform_endpoint(video_id: str, bins: int = 1000) -> JSONResponse:
        manager: JobManager = app.state.job_manager
        try:
            data = manager.get_video_waveform(video_id, bins=bins)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"提取音轨波形失败：{exc}") from exc
        if data is None:
            raise HTTPException(status_code=404, detail="源视频会话已过期，请重新选择视频。")
        return JSONResponse(data)

    @app.post("/api/videos/{video_id}/detect-pitch", status_code=202)
    async def create_pitch_detection_task(video_id: str, request: Request) -> JSONResponse:
        body: dict = {}
        raw_body = await request.body()
        if raw_body.strip():
            try:
                parsed = json.loads(raw_body.decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as exc:
                raise HTTPException(status_code=400, detail="听音参数 JSON 格式无效。") from exc
            if not isinstance(parsed, dict):
                raise HTTPException(status_code=400, detail="听音参数必须是 JSON 对象。")
            body = parsed

        raw_known = body.get("known_codes")
        known_codes: tuple[str, ...] = ()
        if raw_known is not None:
            if not isinstance(raw_known, list):
                raise HTTPException(status_code=400, detail="known_codes 必须是字符串数组。")
            known_codes = tuple(str(item).strip() for item in raw_known[:2000] if str(item).strip())

        min_note_ms = _parse_optional_json_int(body.get("min_note_ms"), "最短音长")
        min_silence_raw = _parse_optional_json_int(body.get("min_silence_ms"), "静音清屏阈值")
        max_gap_raw = _parse_optional_json_int(body.get("max_gap_merge_ms"), "气口合并阈值")
        ref_a4_raw = _parse_optional_json_float(body.get("ref_a4_hz"), "基准音高 A4")
        f_min_hz = _parse_optional_json_float(body.get("f_min_hz"), "最低检测频率")
        f_max_hz = _parse_optional_json_float(body.get("f_max_hz"), "最高检测频率")
        split_rep = bool(body.get("split_repeated_notes", False))

        config = PitchDetectConfig(
            range_preset=str(body.get("range_preset") or "assets").strip(),  # type: ignore[arg-type]
            accidental_mode=str(body.get("accidental_mode") or "auto").strip(),  # type: ignore[arg-type]
            sensitivity=str(body.get("sensitivity") or "standard").strip(),  # type: ignore[arg-type]
            min_note_ms=min_note_ms,
            min_silence_ms=min_silence_raw if min_silence_raw is not None else 120,
            max_gap_merge_ms=max_gap_raw if max_gap_raw is not None else 45,
            ref_a4_hz=ref_a4_raw if ref_a4_raw is not None else 440.0,
            split_repeated_notes=split_rep,
            known_codes=known_codes,
            f_min_hz=f_min_hz,
            f_max_hz=f_max_hz,
        )

        edit_plan = _parse_video_edit_plan(body.get("edit_plan"))

        manager: JobManager = app.state.job_manager
        try:
            record = manager.submit_pitch_task(video_id, config, edit_plan=edit_plan)
        except FileNotFoundError as exc:
            return JSONResponse(
                status_code=404,
                content={"detail": str(exc), "error_code": "video_session_expired"},
            )
        except (ValueError, PitchDetectError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        return JSONResponse(
            status_code=202,
            content={
                "task_id": record.task_id,
                "video_id": record.video_id,
                "status": record.status,
            },
        )

    @app.get("/api/pitch-tasks/{task_id}")
    def get_pitch_detection_task(task_id: str) -> JSONResponse:
        manager: JobManager = app.state.job_manager
        record = manager.get_pitch_task(task_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"未找到听音识别任务：{task_id}")
        return JSONResponse(_serialize_pitch_task(record))

    @app.post("/api/pitch-tasks/{task_id}/cancel")
    def cancel_pitch_detection_task(task_id: str) -> JSONResponse:
        manager: JobManager = app.state.job_manager
        record = manager.cancel_pitch_task(task_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"未找到听音识别任务：{task_id}")
        return JSONResponse(
            {
                "task_id": record.task_id,
                "cancelled": True,
                "status": record.status,
            }
        )

    @app.post("/api/asset-folders/{folder_id}/refresh")
    def refresh_asset_folder(folder_id: str) -> JSONResponse:
        manager: JobManager = app.state.job_manager
        result = manager.scan_asset_folder(folder_id)
        if result is None:
            raise HTTPException(status_code=404, detail="素材文件夹会话已失效或目录已不存在，请重新选择文件夹。")
        return JSONResponse(result)

    @app.get("/api/asset-folders/{folder_id}/preview/{code}")
    def preview_asset_folder_file(folder_id: str, code: str) -> FileResponse:
        manager: JobManager = app.state.job_manager
        asset_path = manager.resolve_asset_folder_preview(folder_id, code)
        if asset_path is None:
            raise HTTPException(status_code=404, detail=f"当前素材文件夹中未找到编码「{code}」")
        mime, _ = mimetypes.guess_type(str(asset_path))
        return FileResponse(
            path=asset_path,
            media_type=mime or "application/octet-stream",
            headers={"Cache-Control": "no-cache, must-revalidate"},
        )

    @app.post("/api/timeline/parse")
    async def parse_timeline_endpoint(request: Request) -> JSONResponse:
        form = await request.form()
        try:
            srt_item = form.get("srt")
            srt_text_item = form.get("srt_text")
            default_end_raw = form.get("default_end_ms")
            preserve_clear = _parse_bool_flag(form.get("preserve_clear_points"))
            default_end_ms = _parse_optional_int(
                default_end_raw if isinstance(default_end_raw, str) else None,
                "视频总时长",
            )
            if default_end_ms is not None and default_end_ms <= 0:
                default_end_ms = None
            if isinstance(srt_item, StarletteUploadFile) and srt_item.filename:
                raw_bytes = await srt_item.read()
            elif isinstance(srt_text_item, str):
                raw_bytes = srt_text_item.encode("utf-8")
            else:
                raise HTTPException(status_code=400, detail="请提供时间轴文件或文本内容。")

            parsed = parse_srt_bytes(
                raw_bytes,
                default_end_ms=default_end_ms,
                keep_clear_events=preserve_clear,
            )
            return JSONResponse(
                {
                    "events": [
                        {
                            "index": ev.index,
                            "start_ms": ev.start_ms,
                            "end_ms": ev.end_ms,
                            "code": ev.code,
                            "explicit_end": ev.explicit_end,
                        }
                        for ev in parsed.events
                    ],
                    "warnings": parsed.warnings,
                    "layout_meta": parsed.layout_meta,
                }
            )
        finally:
            await form.close()

    @app.post("/api/jobs", status_code=202)
    async def create_render_job(request: Request) -> JSONResponse:
        form = await request.form()
        try:
            scale_mode_raw = str(form.get("scale_mode") or "ratio").strip()
            if scale_mode_raw not in ("ratio", "width", "height", "box"):
                raise HTTPException(status_code=400, detail=f"不支持的缩放方式：{scale_mode_raw}")
            scale_mode: Literal["ratio", "width", "height", "box"] = scale_mode_raw  # type: ignore[assignment]

            x_val = _parse_int(form.get("x") if isinstance(form.get("x"), str) else None, "横坐标 X", default=0)
            y_val = _parse_int(form.get("y") if isinstance(form.get("y"), str) else None, "纵坐标 Y", default=0)
            ratio_raw = form.get("scale_ratio") if isinstance(form.get("scale_ratio"), str) else None
            scale_ratio_val = (
                _parse_float(ratio_raw, "缩放比例", default=1.0)
                if scale_mode == "ratio"
                else 1.0
            )
            width_raw = form.get("target_width") if isinstance(form.get("target_width"), str) else None
            height_raw = form.get("target_height") if isinstance(form.get("target_height"), str) else None

            layout = LayoutConfig(
                x=x_val,
                y=y_val,
                scale_mode=scale_mode,
                scale_ratio=scale_ratio_val,
                target_width=_parse_optional_int(width_raw, "目标宽度"),
                target_height=_parse_optional_int(height_raw, "目标高度"),
                align="top_left",
            )
            try:
                layout.validate()
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=f"排版缩放参数有误：{exc}") from exc

            edit_plan = _parse_video_edit_plan(form.get("edit_plan"))

            srt_item = form.get("srt")
            srt_text_item = form.get("srt_text")
            if isinstance(srt_item, StarletteUploadFile) and srt_item.filename:
                srt_bytes = await srt_item.read()
            elif isinstance(srt_text_item, str) and srt_text_item.strip():
                srt_bytes = srt_text_item.encode("utf-8")
            elif edit_plan is not None:
                srt_bytes = b""
            else:
                raise HTTPException(status_code=400, detail="请先打好时间轴、上传时间轴文件，或剪辑视频后再导出。")

            manager: JobManager = app.state.job_manager

            # Source video: either reusable video_id session or direct upload.
            video_id_raw = form.get("video_id")
            video_item = form.get("video")
            reused_video_session = None
            if isinstance(video_id_raw, str) and video_id_raw.strip():
                reused_video_session = manager.touch_video_session(video_id_raw.strip())
                if reused_video_session is None and not (
                    isinstance(video_item, StarletteUploadFile) and video_item.filename
                ):
                    return JSONResponse(
                        status_code=400,
                        content={
                            "detail": "源视频缓存已过期，请重新选择视频文件。",
                            "error_code": "video_session_expired",
                        },
                        headers={"X-Error-Code": "video_session_expired"},
                    )
            elif not (isinstance(video_item, StarletteUploadFile) and video_item.filename):
                raise HTTPException(status_code=400, detail="请先选择一个源视频文件。")

            # Asset source: controlled local folder session, uploaded files, or folder + exclusions/overrides.
            folder_id_raw = form.get("asset_folder_id")
            folder_session = None
            if isinstance(folder_id_raw, str) and folder_id_raw.strip():
                folder_session = manager.get_asset_folder(folder_id_raw.strip())
                if folder_session is None:
                    return JSONResponse(
                        status_code=400,
                        content={
                            "detail": "所选素材文件夹会话已失效或目录已移动，请重新点击文件夹图标导入。",
                            "error_code": "asset_folder_expired",
                        },
                        headers={"X-Error-Code": "asset_folder_expired"},
                    )

            excluded_codes = _parse_excluded_codes(form.get("excluded_codes"))
            uploaded_assets = [
                item
                for item in form.getlist("assets")
                if isinstance(item, StarletteUploadFile) and item.filename
            ]

            job_id, work_dir = manager.allocate_job_dir()
            try:
                if reused_video_session is not None:
                    video_path = reused_video_session.path
                    cleanup_video_after = False
                else:
                    assert isinstance(video_item, StarletteUploadFile)
                    video_name = _safe_filename(video_item.filename, "source.mp4")
                    video_path = work_dir / f"input_{video_name}"
                    _save_upload_file(video_item, video_path)
                    cleanup_video_after = True

                assets_recursive = False
                override_assets_dir: Path | None = None
                job_excluded_codes: set[str] | None = None
                if folder_session is not None:
                    # Zero-copy: read user's folder directly and only stage optional manual override uploads.
                    assets_dir = folder_session.root_path
                    cleanup_assets_after = False
                    assets_recursive = True
                    job_excluded_codes = excluded_codes or None
                    if uploaded_assets:
                        override_assets_dir = work_dir / "override_assets"
                        _save_uploaded_assets_dedup(uploaded_assets, override_assets_dir)
                else:
                    assets_dir = work_dir / "assets"
                    _save_uploaded_assets_dedup(uploaded_assets, assets_dir)
                    cleanup_assets_after = True

                record = manager.submit_render_job(
                    job_id=job_id,
                    work_dir=work_dir,
                    video_path=video_path,
                    srt_bytes=srt_bytes,
                    assets_dir=assets_dir,
                    layout=layout,
                    cleanup_video_after=cleanup_video_after,
                    cleanup_assets_after=cleanup_assets_after,
                    assets_recursive=assets_recursive,
                    video_id=reused_video_session.video_id if reused_video_session is not None else None,
                    excluded_codes=job_excluded_codes,
                    override_assets_dir=override_assets_dir,
                    cleanup_override_assets_after=True,
                    edit_plan=edit_plan,
                )
            except HTTPException:
                shutil.rmtree(work_dir, ignore_errors=True)
                raise
            except Exception as exc:
                shutil.rmtree(work_dir, ignore_errors=True)
                raise HTTPException(status_code=500, detail=f"创建合成任务失败：{exc}") from exc

            return JSONResponse(
                status_code=202,
                content={
                    "job_id": record.job_id,
                    "status": record.status,
                },
            )
        finally:
            await form.close()

    @app.get("/api/jobs/{job_id}")
    def get_render_job(job_id: str) -> JSONResponse:
        record = app.state.job_manager.get_job(job_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"未找到任务: {job_id}")
        return JSONResponse(
            {
                "job_id": record.job_id,
                "status": record.status,
                "progress": record.progress,
                "message": record.message,
                "missing_codes": record.missing_codes,
                "warnings": record.warnings,
                "error": record.error,
                "output_url": f"/api/jobs/{record.job_id}/output" if record.output_path else None,
            }
        )

    @app.get("/api/jobs/{job_id}/output")
    def get_render_output(job_id: str, download: bool = False) -> FileResponse:
        record = app.state.job_manager.get_job(job_id)
        if record is None or record.output_path is None or not record.output_path.is_file():
            raise HTTPException(status_code=404, detail="合成视频尚未就绪或已清理")
        filename = f"overlay_{job_id}.mp4" if download else None
        return FileResponse(
            path=record.output_path,
            media_type="video/mp4",
            filename=filename,
        )

    return app


app = create_app()
