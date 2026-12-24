"""Background render job orchestration, reusable video sessions, and temp workspaces.

Decoupled from FastAPI (Constitution C6) so both web routes and desktop pywebview
actions can submit and monitor render tasks without HTTP upload overhead.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
from threading import Lock
import time
import uuid

from app.assets import AssetCatalog, prepare_asset_cache
from app.models import JobRecord, LayoutConfig, VideoSession
from app.renderer import probe_video, render_overlay_video
from app.runtime import get_work_root
from app.srt_parser import parse_srt_bytes


class JobManager:
    """Manages isolated per-job temp directories, video cache sessions, and background workers."""

    def __init__(
        self,
        work_root: Path | None = None,
        *,
        max_workers: int = 2,
        max_cache_memory_mb: int = 512,
    ) -> None:
        self.work_root = work_root or get_work_root()
        self.work_root.mkdir(parents=True, exist_ok=True)
        self.videos_root = self.work_root / "videos"
        self.videos_root.mkdir(parents=True, exist_ok=True)
        self.max_cache_memory_mb = max_cache_memory_mb
        self._jobs: dict[str, JobRecord] = {}
        self._created_at: dict[str, float] = {}
        self._videos: dict[str, VideoSession] = {}
        self._lock = Lock()
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="musec-render")

    def allocate_job_dir(self) -> tuple[str, Path]:
        """Allocate a unique job ID and isolated writable working directory."""
        job_id = uuid.uuid4().hex[:12]
        job_dir = self.work_root / f"job_{job_id}"
        job_dir.mkdir(parents=True, exist_ok=True)
        return job_id, job_dir

    def allocate_video_path(self, safe_filename: str) -> tuple[str, Path]:
        """Allocate a reusable video session ID and storage path."""
        video_id = uuid.uuid4().hex[:12]
        video_dir = self.videos_root / f"vid_{video_id}"
        video_dir.mkdir(parents=True, exist_ok=True)
        return video_id, video_dir / safe_filename

    def register_video_session(self, video_id: str, filename: str, video_path: Path) -> VideoSession:
        """Probe and register an uploaded source video for zero-reupload pack/layout re-exports."""
        info = probe_video(video_path)
        session = VideoSession(
            video_id=video_id,
            filename=filename,
            path=video_path,
            info=info,
            created_at=time.time(),
        )
        with self._lock:
            self._videos[video_id] = session
        return session

    def get_video_session(self, video_id: str) -> VideoSession | None:
        """Look up a cached source video session by ID."""
        with self._lock:
            session = self._videos.get(video_id)
        if session is not None and not session.path.is_file():
            with self._lock:
                self._videos.pop(video_id, None)
            return None
        return session

    def _update(self, job_id: str, **fields) -> None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                return
            for key, value in fields.items():
                setattr(record, key, value)

    def submit_render_job(
        self,
        *,
        job_id: str,
        work_dir: Path,
        video_path: Path,
        srt_bytes: bytes,
        assets_dir: Path,
        layout: LayoutConfig,
        cleanup_video_after: bool = True,
        cleanup_assets_after: bool = True,
    ) -> JobRecord:
        """Register and asynchronously execute a render task."""
        layout.validate()
        self.cleanup_expired_jobs(max_age_seconds=3600)

        record = JobRecord(
            job_id=job_id,
            work_dir=work_dir,
            status="queued",
            progress=0,
            message="已加入队列，准备开始合成…",
        )
        with self._lock:
            self._jobs[job_id] = record
            self._created_at[job_id] = time.time()

        self._executor.submit(
            self._run_job,
            job_id,
            work_dir,
            video_path,
            srt_bytes,
            assets_dir,
            layout,
            cleanup_video_after,
            cleanup_assets_after,
        )
        return record

    def _run_job(
        self,
        job_id: str,
        work_dir: Path,
        video_path: Path,
        srt_bytes: bytes,
        assets_dir: Path,
        layout: LayoutConfig,
        cleanup_video_after: bool,
        cleanup_assets_after: bool,
    ) -> None:
        try:
            self._update(job_id, status="running", progress=5, message="正在探测源视频时长与画面信息…")
            video_info = probe_video(video_path)

            self._update(job_id, progress=10, message="正在解析时间轴文件（支持单/双时间戳）…")
            srt_result = parse_srt_bytes(srt_bytes, default_end_ms=video_info.duration_ms)

            self._update(job_id, progress=15, message="正在缩放贴图并准备透明画布缓存…")
            catalog = AssetCatalog.from_directory(assets_dir)
            referenced_codes = [event.code for event in srt_result.events]
            asset_cache = prepare_asset_cache(
                catalog,
                referenced_codes,
                layout,
                max_memory_mb=self.max_cache_memory_mb,
            )

            output_path = work_dir / f"output_{job_id}.mp4"

            def _on_render_progress(render_pct: int, msg: str) -> None:
                mapped_pct = 20 + int(render_pct * 0.78)
                self._update(job_id, progress=min(98, mapped_pct), message=msg)

            self._update(job_id, progress=20, message="正在逐帧推流并合成 MP4…")
            result = render_overlay_video(
                video_path=video_path,
                events=srt_result.events,
                asset_cache=asset_cache,
                layout=layout,
                output_path=output_path,
                video_info=video_info,
                on_progress=_on_render_progress,
            )

            all_warnings = [*srt_result.warnings, *result.warnings]
            self._update(
                job_id,
                status="completed",
                progress=100,
                message="合成完成，可以预览或保存视频了！",
                output_path=result.output_path,
                missing_codes=result.missing_codes,
                warnings=all_warnings,
            )
        except Exception as exc:
            self._update(
                job_id,
                status="failed",
                message="合成失败",
                error=str(exc),
            )
        finally:
            # Only reclaim temporary per-job uploads; NEVER delete reusable sessions or user packs/!
            if cleanup_video_after:
                try:
                    if video_path.is_file():
                        video_path.unlink(missing_ok=True)
                except OSError:
                    pass
            if cleanup_assets_after and assets_dir.is_dir():
                shutil.rmtree(assets_dir, ignore_errors=True)

    def get_job(self, job_id: str) -> JobRecord | None:
        """Look up a job record by ID."""
        with self._lock:
            return self._jobs.get(job_id)

    def cleanup_expired_jobs(self, max_age_seconds: int = 3600) -> int:
        """Delete stale temporary job directories and expired cached videos."""
        now = time.time()
        removed = 0

        active_dirs: set[Path] = set()
        expired_ids: list[str] = []
        expired_video_ids: list[str] = []
        with self._lock:
            for jid, rec in self._jobs.items():
                if rec.status in ("queued", "running"):
                    active_dirs.add(rec.work_dir.resolve())
                else:
                    created = self._created_at.get(jid, now)
                    if now - created > max_age_seconds:
                        expired_ids.append(jid)
            for jid in expired_ids:
                rec = self._jobs.pop(jid, None)
                self._created_at.pop(jid, None)
                if rec is not None and rec.work_dir.exists():
                    shutil.rmtree(rec.work_dir, ignore_errors=True)
                    removed += 1

            # Keep cached session videos for at least 2x max_age_seconds so users can re-export freely.
            video_ttl = max(max_age_seconds * 2, 7200)
            for vid, session in self._videos.items():
                if now - session.created_at > video_ttl:
                    expired_video_ids.append(vid)
            for vid in expired_video_ids:
                session = self._videos.pop(vid, None)
                if session is not None and session.path.parent.exists():
                    shutil.rmtree(session.path.parent, ignore_errors=True)
                    removed += 1

        # Sweep orphaned job dirs left from earlier launches
        if self.work_root.is_dir():
            for child in self.work_root.iterdir():
                if not child.is_dir() or not child.name.startswith("job_"):
                    continue
                if child.resolve() in active_dirs:
                    continue
                try:
                    age = now - child.stat().st_mtime
                except OSError:
                    continue
                if age > max_age_seconds:
                    shutil.rmtree(child, ignore_errors=True)
                    removed += 1

        # Sweep orphaned cached video dirs
        if self.videos_root.is_dir():
            video_ttl = max(max_age_seconds * 2, 7200)
            with self._lock:
                live_video_dirs = {s.path.parent.resolve() for s in self._videos.values()}
            for child in self.videos_root.iterdir():
                if not child.is_dir() or not child.name.startswith("vid_"):
                    continue
                if child.resolve() in live_video_dirs:
                    continue
                try:
                    age = now - child.stat().st_mtime
                except OSError:
                    continue
                if age > video_ttl:
                    shutil.rmtree(child, ignore_errors=True)
                    removed += 1

        return removed

    def shutdown(self) -> None:
        """Gracefully shut down background workers."""
        self._executor.shutdown(wait=True)
