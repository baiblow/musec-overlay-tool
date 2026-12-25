"""Background render job orchestration, reusable video sessions, and temp workspaces.

Decoupled from FastAPI (Constitution C6) so both web routes and desktop pywebview
actions can submit and monitor render tasks without HTTP upload overhead.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
from pathlib import Path
import shutil
from threading import Lock
import time
import uuid

from app.assets import AssetCatalog, DirectoryAssetSource, is_safe_asset_code, prepare_asset_cache
from app.models import AssetFolderSession, JobRecord, LayoutConfig, VideoSession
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
        self._asset_folders: dict[str, AssetFolderSession] = {}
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
        """Probe and register an uploaded source video for zero-reupload folder/layout re-exports."""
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

    def register_asset_folder(self, folder_path: Path, *, max_sessions: int = 64) -> AssetFolderSession:
        """Register a user-selected local asset folder under a random session ID (never mutating it)."""
        resolved = folder_path.resolve()
        if not resolved.is_dir():
            raise ValueError("所选路径不是有效文件夹。")
        folder_id = uuid.uuid4().hex[:12]
        folder_name = resolved.name or str(resolved)
        now = time.time()
        session = AssetFolderSession(
            folder_id=folder_id,
            folder_name=folder_name,
            root_path=resolved,
            last_accessed=now,
        )
        with self._lock:
            self._asset_folders[folder_id] = session
            while len(self._asset_folders) > max_sessions:
                oldest_id = min(self._asset_folders, key=lambda fid: self._asset_folders[fid].last_accessed)
                if oldest_id == folder_id:
                    break
                self._asset_folders.pop(oldest_id, None)
        return session

    def get_asset_folder(self, folder_id: str) -> AssetFolderSession | None:
        """Return a registered local asset folder session, dropping stale deleted folders."""
        with self._lock:
            session = self._asset_folders.get(folder_id)
            if session is None:
                return None
            if not session.root_path.is_dir():
                self._asset_folders.pop(folder_id, None)
                return None
            refreshed = replace(session, last_accessed=time.time())
            self._asset_folders[folder_id] = refreshed
            return refreshed

    def scan_asset_folder(self, folder_id: str) -> dict | None:
        """Recursively scan a registered asset folder and return structured metadata + content revision."""
        session = self.get_asset_folder(folder_id)
        if session is None:
            return None
        root_resolved = session.root_path.resolve()
        source = DirectoryAssetSource(root_resolved, recursive=True)
        catalog = AssetCatalog.from_source(source)

        digest = hashlib.sha1()
        assets_list: list[dict[str, object]] = []
        items_sorted = sorted(
            catalog.mapping.items(),
            key=lambda pair: (
                pair[1].resolve().relative_to(root_resolved).as_posix().casefold()
                if pair[1].resolve().is_relative_to(root_resolved)
                else pair[1].name.casefold()
            ),
        )
        for norm_key, file_path in items_sorted:
            try:
                resolved_file = file_path.resolve()
                if not resolved_file.is_relative_to(root_resolved):
                    continue
                rel_posix = resolved_file.relative_to(root_resolved).as_posix()
                st = resolved_file.stat()
            except OSError:
                continue
            digest.update(f"{norm_key}|{rel_posix}|{st.st_size}|{st.st_mtime_ns}\n".encode("utf-8", errors="ignore"))
            assets_list.append(
                {
                    "code": file_path.stem,
                    "filename": file_path.name,
                    "rel_path": rel_posix,
                    "is_gif": file_path.suffix.lower() == ".gif",
                }
            )
        revision = digest.hexdigest()[:12]
        return {
            "folder_id": session.folder_id,
            "folder_name": session.folder_name,
            "revision": revision,
            "asset_count": len(assets_list),
            "assets": assets_list,
            "warnings": list(catalog.warnings),
        }

    def resolve_asset_folder_preview(self, folder_id: str, code: str) -> Path | None:
        """Safely resolve a single asset preview file inside a registered local folder."""
        if not is_safe_asset_code(code):
            return None
        session = self.get_asset_folder(folder_id)
        if session is None:
            return None
        root_resolved = session.root_path.resolve()
        catalog = AssetCatalog.from_source(DirectoryAssetSource(root_resolved, recursive=True))
        matched = catalog.resolve(code)
        if matched is None:
            return None
        try:
            resolved_file = matched.resolve()
            if not resolved_file.is_relative_to(root_resolved) or not resolved_file.is_file():
                return None
            return resolved_file
        except OSError:
            return None

    def get_video_session(self, video_id: str) -> VideoSession | None:
        """Look up a cached source video session by ID."""
        with self._lock:
            session = self._videos.get(video_id)
        if session is not None and not session.path.is_file():
            with self._lock:
                self._videos.pop(video_id, None)
            return None
        return session

    def touch_video_session(self, video_id: str) -> VideoSession | None:
        """Refresh a cached video session timestamp so active reuse does not expire mid-flight."""
        with self._lock:
            session = self._videos.get(video_id)
            if session is None:
                return None
            if not session.path.is_file():
                self._videos.pop(video_id, None)
                return None
            refreshed = replace(session, created_at=time.time())
            self._videos[video_id] = refreshed
            return refreshed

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
        assets_recursive: bool = False,
        video_id: str | None = None,
    ) -> JobRecord:
        """Register and asynchronously execute a render task."""
        layout.validate()

        record = JobRecord(
            job_id=job_id,
            work_dir=work_dir,
            status="queued",
            progress=0,
            message="已加入队列，准备开始合成…",
            video_id=video_id,
            video_path=video_path,
        )
        now = time.time()
        resolved_video = video_path.resolve()
        with self._lock:
            self._jobs[job_id] = record
            self._created_at[job_id] = now
            # Protect and renew any reused video session BEFORE running expiration cleanup (B2-05).
            if video_id and video_id in self._videos:
                self._videos[video_id] = replace(self._videos[video_id], created_at=now)
            else:
                for vid, sess in list(self._videos.items()):
                    if sess.path.resolve() == resolved_video:
                        self._videos[vid] = replace(sess, created_at=now)
                        record.video_id = vid
                        break

        self.cleanup_expired_jobs(max_age_seconds=3600)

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
            assets_recursive,
        )
        return self._snapshot_record(record)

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
        assets_recursive: bool,
    ) -> None:
        try:
            self._update(job_id, status="running", progress=5, message="正在探测源视频时长与画面信息…")
            video_info = probe_video(video_path)

            self._update(job_id, progress=10, message="正在解析时间轴文件（支持单/双时间戳）…")
            srt_result = parse_srt_bytes(srt_bytes, default_end_ms=video_info.duration_ms)

            self._update(job_id, progress=15, message="正在缩放贴图并准备透明画布缓存…")
            catalog = AssetCatalog.from_directory(assets_dir, recursive=assets_recursive)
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
            # Only reclaim temporary per-job uploads inside work_root; NEVER delete reusable sessions or user folders!
            if cleanup_video_after:
                try:
                    if video_path.is_file() and video_path.resolve().is_relative_to(self.work_root.resolve()):
                        video_path.unlink(missing_ok=True)
                except OSError:
                    pass
            if cleanup_assets_after and assets_dir.is_dir():
                try:
                    if assets_dir.resolve().is_relative_to(self.work_root.resolve()):
                        shutil.rmtree(assets_dir, ignore_errors=True)
                except OSError:
                    pass

    @staticmethod
    def _snapshot_record(record: JobRecord) -> JobRecord:
        return JobRecord(
            job_id=record.job_id,
            work_dir=record.work_dir,
            status=record.status,
            progress=record.progress,
            message=record.message,
            output_path=record.output_path,
            missing_codes=list(record.missing_codes),
            warnings=list(record.warnings),
            error=record.error,
            video_id=record.video_id,
            video_path=record.video_path,
        )

    def get_job(self, job_id: str) -> JobRecord | None:
        """Return an isolated point-in-time snapshot of a job record by ID."""
        with self._lock:
            record = self._jobs.get(job_id)
            return self._snapshot_record(record) if record is not None else None

    def cleanup_expired_jobs(self, max_age_seconds: int = 3600) -> int:
        """Delete stale temporary job directories and expired cached videos."""
        now = time.time()
        removed = 0

        active_dirs: set[Path] = set()
        active_video_ids: set[str] = set()
        active_video_dirs: set[Path] = set()
        expired_ids: list[str] = []
        expired_video_ids: list[str] = []
        with self._lock:
            for jid, rec in self._jobs.items():
                if rec.status in ("queued", "running"):
                    active_dirs.add(rec.work_dir.resolve())
                    if rec.video_id:
                        active_video_ids.add(rec.video_id)
                    if rec.video_path is not None:
                        active_video_dirs.add(rec.video_path.parent.resolve())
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

            # Keep cached session videos for at least 2x max_age_seconds and NEVER delete any
            # session currently referenced by a queued or running render job (B2-05).
            video_ttl = max(max_age_seconds * 2, 7200)
            for vid, session in self._videos.items():
                if vid in active_video_ids or session.path.parent.resolve() in active_video_dirs:
                    continue
                if now - session.created_at > video_ttl:
                    expired_video_ids.append(vid)
            for vid in expired_video_ids:
                session = self._videos.pop(vid, None)
                if session is not None and session.path.parent.exists():
                    shutil.rmtree(session.path.parent, ignore_errors=True)
                    removed += 1

            live_video_dirs = {s.path.parent.resolve() for s in self._videos.values()} | active_video_dirs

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
