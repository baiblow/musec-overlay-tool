"""Thin FastAPI application layer (Constitution C6).

All video/SRT/asset/pack processing logic lives in pure-Python modules; this module only
handles HTTP endpoints, safe upload streaming, static asset serving, and serialization.
"""

from __future__ import annotations

from collections.abc import Callable
import math
import mimetypes
from pathlib import Path
import shutil
import threading
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.assets import SUPPORTED_ASSET_EXTENSIONS
from app.jobs import JobManager
from app.models import LayoutConfig
from app.packs import PackInfo, PackManager
from app.runtime import (
    get_packs_dir,
    get_web_dir,
    get_work_root,
    is_frozen,
    open_folder_in_explorer,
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


def _serialize_pack(pack: PackInfo) -> dict:
    return {
        "name": pack.name,
        "asset_count": pack.asset_count,
        "codes": pack.codes,
        "code_to_filename": pack.code_to_filename,
        "warnings": pack.warnings,
        "revision": pack.revision,
    }


def create_app(
    job_manager: JobManager | None = None,
    pack_manager: PackManager | None = None,
    *,
    shutdown_callback: Callable[[], None] | None = None,
    can_shutdown: Callable[[], bool] | bool | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title="通用视频素材贴图合成工具",
        version="0.2.0",
    )
    app.state.job_manager = job_manager or JobManager()
    app.state.pack_manager = pack_manager or PackManager(get_packs_dir())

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
        packs_mgr: PackManager = app.state.pack_manager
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
                "packs_dir": str(packs_mgr.packs_dir),
                "pipeline_ready": ffmpeg.available and ffprobe.available,
                "can_shutdown": _is_shutdown_enabled(),
            }
        )

    @app.post("/api/shutdown")
    def request_shutdown() -> JSONResponse:
        if not _is_shutdown_enabled() or shutdown_callback is None:
            raise HTTPException(status_code=403, detail="当前运行模式未开启网页关闭服务功能。")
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
                _save_upload_file(video_item, video_path)
                session = manager.register_video_session(video_id, safe_name, video_path)
            except Exception as exc:
                shutil.rmtree(video_path.parent, ignore_errors=True)
                raise HTTPException(status_code=400, detail=f"读取源视频失败：{exc}") from exc

            return JSONResponse(
                {
                    "video_id": session.video_id,
                    "filename": session.filename,
                    "width": session.info.width,
                    "height": session.info.height,
                    "fps": round(float(session.info.fps), 3),
                    "duration_ms": session.info.duration_ms,
                    "has_audio": session.info.has_audio,
                    "rotation": session.info.rotation,
                    "stream_url": f"/api/videos/{session.video_id}/stream",
                }
            )
        finally:
            await form.close()

    @app.get("/api/videos/{video_id}/stream")
    def stream_session_video(video_id: str) -> FileResponse:
        manager: JobManager = app.state.job_manager
        session = manager.get_video_session(video_id)
        if session is None:
            raise HTTPException(status_code=404, detail="源视频会话已过期，请重新选择视频。")
        mime, _ = mimetypes.guess_type(str(session.path))
        return FileResponse(path=session.path, media_type=mime or "video/mp4")

    @app.get("/api/packs")
    def list_asset_packs() -> JSONResponse:
        packs_mgr: PackManager = app.state.pack_manager
        packs = packs_mgr.list_packs()
        return JSONResponse(
            {
                "packs_dir": str(packs_mgr.packs_dir),
                "packs": [_serialize_pack(p) for p in packs],
            }
        )

    @app.post("/api/packs")
    async def create_or_update_asset_pack(request: Request) -> JSONResponse:
        form = await request.form()
        try:
            pack_name = str(form.get("pack_name") or "").strip()
            if not pack_name:
                raise HTTPException(status_code=400, detail="请填写素材包名称。")

            uploaded_files: list[tuple[str, bytes]] = []
            for item in form.getlist("files"):
                if not isinstance(item, StarletteUploadFile) or not item.filename:
                    continue
                uploaded_files.append((item.filename, await item.read()))

            packs_mgr: PackManager = app.state.pack_manager
            try:
                info = packs_mgr.create_or_update_pack(pack_name, uploaded_files)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

            return JSONResponse({"pack": _serialize_pack(info)}, status_code=201)
        finally:
            await form.close()

    @app.post("/api/packs/open-folder")
    def open_packs_folder() -> JSONResponse:
        packs_mgr: PackManager = app.state.pack_manager
        packs_mgr.packs_dir.mkdir(parents=True, exist_ok=True)
        opened = open_folder_in_explorer(packs_mgr.packs_dir)
        return JSONResponse({"opened": opened, "packs_dir": str(packs_mgr.packs_dir)})

    @app.get("/api/packs/{pack_name}/preview/{code}")
    def preview_pack_asset(pack_name: str, code: str) -> FileResponse:
        packs_mgr: PackManager = app.state.pack_manager
        try:
            asset_path = packs_mgr.resolve_preview_file(pack_name, code)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if asset_path is None or not asset_path.is_file():
            raise HTTPException(status_code=404, detail=f"素材包「{pack_name}」中未找到编码「{code}」")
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

            srt_item = form.get("srt")
            srt_text_item = form.get("srt_text")
            if isinstance(srt_item, StarletteUploadFile) and srt_item.filename:
                srt_bytes = await srt_item.read()
            elif isinstance(srt_text_item, str) and srt_text_item.strip():
                srt_bytes = srt_text_item.encode("utf-8")
            else:
                raise HTTPException(status_code=400, detail="请先打好时间轴或上传时间轴文件（.srt / .lrc / .txt）。")

            manager: JobManager = app.state.job_manager
            packs_mgr: PackManager = app.state.pack_manager

            # Source video: either reusable video_id session (Phase 2) or direct upload (Phase 1).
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

            # Asset source: either named local pack folder (Phase 2) or uploaded files (Phase 1).
            pack_name_raw = form.get("pack_name")
            pack_dir: Path | None = None
            if isinstance(pack_name_raw, str) and pack_name_raw.strip():
                try:
                    pack_dir = packs_mgr.get_pack_dir(pack_name_raw.strip())
                except (ValueError, FileNotFoundError) as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc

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

                if pack_dir is not None:
                    assets_dir = pack_dir
                    cleanup_assets_after = False
                else:
                    assets_dir = work_dir / "assets"
                    assets_dir.mkdir(parents=True, exist_ok=True)
                    for idx, item in enumerate(form.getlist("assets")):
                        if not isinstance(item, StarletteUploadFile) or not item.filename:
                            continue
                        safe_name = _safe_filename(item.filename, f"asset_{idx}")
                        if Path(safe_name).suffix.lower() not in SUPPORTED_ASSET_EXTENSIONS:
                            continue
                        _save_upload_file(item, assets_dir / safe_name)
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
                    video_id=reused_video_session.video_id if reused_video_session is not None else None,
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
