"""Background render job orchestration, reusable video sessions, and temp workspaces.

Decoupled from FastAPI (Constitution C6) so both web routes and desktop pywebview
actions can submit and monitor render tasks without HTTP upload overhead.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
from threading import Lock
import time
import uuid

from app.assets import AssetCatalog, DirectoryAssetSource, is_safe_asset_code, prepare_asset_cache
from app.models import AssetFolderSession, JobRecord, LayoutConfig, VideoInfo, VideoSession
from app.renderer import probe_video, render_overlay_video
from app.runtime import get_work_root
from app.srt_parser import parse_srt_bytes

MAX_RECENT_VIDEOS = 8
MAX_CACHED_RECENT_VIDEOS = 5
_RECENT_CACHE_TTL_SECONDS = 7 * 24 * 3600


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
        self.recent_videos_file = self.work_root / "recent_videos.json"
        self.max_cache_memory_mb = max_cache_memory_mb
        self._jobs: dict[str, JobRecord] = {}
        self._created_at: dict[str, float] = {}
        self._videos: dict[str, VideoSession] = {}
        self._asset_folders: dict[str, AssetFolderSession] = {}
        self._lock = Lock()
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="musec-render")
        self._load_recent_videos()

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

    def _is_inside_videos_root(self, video_path: Path) -> bool:
        try:
            return video_path.resolve().is_relative_to(self.videos_root.resolve())
        except OSError:
            return False

    def _delete_cached_video_dir_if_safe(self, session: VideoSession) -> bool:
        if session.source_kind != "cached":
            return False
        if not self._is_inside_videos_root(session.path):
            return False
        parent = session.path.parent
        if parent.resolve() == self.videos_root.resolve() or not parent.name.startswith("vid_"):
            return False
        if parent.exists():
            shutil.rmtree(parent, ignore_errors=True)
            return True
        return False

    def _serialize_recent_record(self, session: VideoSession) -> dict:
        return {
            "video_id": session.video_id,
            "filename": session.filename,
            "path": str(session.path),
            "source_kind": session.source_kind,
            "last_used_at": session.created_at,
            "width": session.info.width,
            "height": session.info.height,
            "fps_num": session.info.fps.numerator,
            "fps_den": session.info.fps.denominator,
            "duration_ms": session.info.duration_ms,
            "total_frames": session.info.total_frames,
            "has_audio": session.info.has_audio,
            "audio_codec": session.info.audio_codec,
            "is_vfr": session.info.is_vfr,
            "rotation": session.info.rotation,
            "video_start_offset_sec": session.info.video_start_offset_sec,
            "audio_duration_ms": session.info.audio_duration_ms,
        }

    def _save_recent_videos_locked(self) -> None:
        ordered = sorted(self._videos.values(), key=lambda s: s.created_at, reverse=True)[:MAX_RECENT_VIDEOS]
        payload = [self._serialize_recent_record(s) for s in ordered]
        tmp_path = self.recent_videos_file.with_suffix(".tmp")
        try:
            tmp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp_path.replace(self.recent_videos_file)
        except OSError:
            tmp_path.unlink(missing_ok=True)

    def _load_recent_videos(self) -> None:
        if not self.recent_videos_file.is_file():
            return
        try:
            raw_list = json.loads(self.recent_videos_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(raw_list, list):
            return

        loaded: list[VideoSession] = []
        changed = False
        for item in raw_list:
            if not isinstance(item, dict):
                changed = True
                continue
            try:
                vid = str(item["video_id"]).strip()
                fname = str(item["filename"]).strip()
                vpath = Path(str(item["path"]))
                if not vid or not fname or not vpath.is_file():
                    changed = True
                    continue
                kind_raw = str(item.get("source_kind") or "cached")
                source_kind = "external" if kind_raw == "external" else "cached"
                fps_num = max(1, int(item.get("fps_num") or 30))
                fps_den = max(1, int(item.get("fps_den") or 1))
                info = VideoInfo(
                    width=int(item["width"]),
                    height=int(item["height"]),
                    fps=Fraction(fps_num, fps_den),
                    duration_ms=int(item["duration_ms"]),
                    total_frames=int(item.get("total_frames") or 0),
                    has_audio=bool(item.get("has_audio", False)),
                    audio_codec=item.get("audio_codec"),
                    is_vfr=bool(item.get("is_vfr", False)),
                    rotation=int(item.get("rotation") or 0),
                    video_start_offset_sec=float(item.get("video_start_offset_sec") or 0.0),
                    audio_duration_ms=item.get("audio_duration_ms"),
                )
                created_at = float(item.get("last_used_at") or time.time())
                loaded.append(
                    VideoSession(
                        video_id=vid,
                        filename=fname,
                        path=vpath,
                        info=info,
                        created_at=created_at,
                        source_kind=source_kind,  # type: ignore[arg-type]
                    )
                )
            except (KeyError, TypeError, ValueError, OSError):
                changed = True
                continue

        loaded.sort(key=lambda s: s.created_at, reverse=True)
        with self._lock:
            for sess in loaded[:MAX_RECENT_VIDEOS]:
                self._videos[sess.video_id] = sess
            if changed or len(loaded) > MAX_RECENT_VIDEOS:
                self._save_recent_videos_locked()

    def _active_video_ids_locked(self) -> set[str]:
        active_ids: set[str] = set()
        for rec in self._jobs.values():
            if rec.status in ("queued", "running") and rec.video_id:
                active_ids.add(rec.video_id)
        return active_ids

    def _trim_recent_videos_locked(self) -> None:
        active_ids = self._active_video_ids_locked()
        ordered = sorted(self._videos.values(), key=lambda s: s.created_at, reverse=True)
        to_delete_dirs: list[VideoSession] = []

        cached_list = [s for s in ordered if s.source_kind == "cached"]
        if len(cached_list) > MAX_CACHED_RECENT_VIDEOS:
            for sess in cached_list[MAX_CACHED_RECENT_VIDEOS:]:
                if sess.video_id in active_ids:
                    continue
                self._videos.pop(sess.video_id, None)
                to_delete_dirs.append(sess)

        ordered_after = sorted(self._videos.values(), key=lambda s: s.created_at, reverse=True)
        if len(ordered_after) > MAX_RECENT_VIDEOS:
            for sess in ordered_after[MAX_RECENT_VIDEOS:]:
                if sess.video_id in active_ids:
                    continue
                self._videos.pop(sess.video_id, None)
                to_delete_dirs.append(sess)

        self._save_recent_videos_locked()
        for sess in to_delete_dirs:
            self._delete_cached_video_dir_if_safe(sess)

    def register_video_session(self, video_id: str, filename: str, video_path: Path) -> VideoSession:
        """Probe and register an uploaded source video for zero-reupload folder/layout re-exports."""
        info = probe_video(video_path)
        session = VideoSession(
            video_id=video_id,
            filename=filename,
            path=video_path,
            info=info,
            created_at=time.time(),
            source_kind="cached",
        )
        with self._lock:
            self._videos[video_id] = session
            self._trim_recent_videos_locked()
        return session

    def register_external_video(self, video_path: Path) -> VideoSession:
        """Bookmark a user-picked local video in-place (zero copy) and refresh its recent history slot."""
        resolved = video_path.resolve()
        if not resolved.is_file():
            raise ValueError("所选视频文件不存在。")
        now = time.time()
        with self._lock:
            for existing in self._videos.values():
                if existing.source_kind == "external":
                    try:
                        if existing.path.resolve() == resolved:
                            refreshed = replace(existing, filename=resolved.name, created_at=now)
                            self._videos[existing.video_id] = refreshed
                            self._trim_recent_videos_locked()
                            return refreshed
                    except OSError:
                        continue
        info = probe_video(resolved)
        video_id = uuid.uuid4().hex[:12]
        session = VideoSession(
            video_id=video_id,
            filename=resolved.name,
            path=resolved,
            info=info,
            created_at=now,
            source_kind="external",
        )
        with self._lock:
            self._videos[video_id] = session
            self._trim_recent_videos_locked()
        return session

    def list_recent_videos(self) -> list[dict]:
        """Return ordered recent video metadata dicts (newest first)."""
        with self._lock:
            ordered = sorted(self._videos.values(), key=lambda s: s.created_at, reverse=True)
            return [
                {
                    "video_id": s.video_id,
                    "filename": s.filename,
                    "width": s.info.width,
                    "height": s.info.height,
                    "fps": round(float(s.info.fps), 3),
                    "duration_ms": s.info.duration_ms,
                    "has_audio": s.info.has_audio,
                    "rotation": s.info.rotation,
                    "source_kind": s.source_kind,
                    "last_used_at": s.created_at,
                    "stream_url": f"/api/videos/{s.video_id}/stream",
                }
                for s in ordered[:MAX_RECENT_VIDEOS]
            ]

    def activate_recent_video(self, video_id: str) -> VideoSession | None:
        """Promote a recent video back to active use; drop it if the underlying file vanished."""
        with self._lock:
            session = self._videos.get(video_id)
            if session is None:
                return None
            if not session.path.is_file():
                removed = self._videos.pop(video_id, None)
                self._save_recent_videos_locked()
                if removed is not None:
                    self._delete_cached_video_dir_if_safe(removed)
                return None
            refreshed = replace(session, created_at=time.time())
            self._videos[video_id] = refreshed
            self._save_recent_videos_locked()
            return refreshed

    def remove_recent_video(self, video_id: str) -> bool:
        """Remove a video from recent history (only deletes disk files for internal cached uploads)."""
        with self._lock:
            session = self._videos.get(video_id)
            if session is None:
                return False
            active_ids = self._active_video_ids_locked()
            self._videos.pop(video_id, None)
            self._save_recent_videos_locked()
            if video_id not in active_ids:
                self._delete_cached_video_dir_if_safe(session)
            return True

    def clear_recent_videos(self, keep_video_id: str | None = None) -> int:
        """Clear recent history except any active rendering videos and optional keep_video_id."""
        with self._lock:
            active_ids = self._active_video_ids_locked()
            protected = set(active_ids)
            if keep_video_id:
                protected.add(keep_video_id)
            removed_sessions: list[VideoSession] = []
            for vid in list(self._videos.keys()):
                if vid in protected:
                    continue
                sess = self._videos.pop(vid, None)
                if sess is not None:
                    removed_sessions.append(sess)
            self._save_recent_videos_locked()
            for sess in removed_sessions:
                self._delete_cached_video_dir_if_safe(sess)
            return len(removed_sessions)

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
        """Look up a cached or bookmarked source video session by ID."""
        with self._lock:
            session = self._videos.get(video_id)
        if session is not None and not session.path.is_file():
            with self._lock:
                self._videos.pop(video_id, None)
                self._save_recent_videos_locked()
            return None
        return session

    def touch_video_session(self, video_id: str) -> VideoSession | None:
        """Refresh a video session timestamp so active reuse does not expire mid-flight."""
        with self._lock:
            session = self._videos.get(video_id)
            if session is None:
                return None
            if not session.path.is_file():
                self._videos.pop(video_id, None)
                self._save_recent_videos_locked()
                return None
            refreshed = replace(session, created_at=time.time())
            self._videos[video_id] = refreshed
            self._save_recent_videos_locked()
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

            # Keep cached recent videos for at least 7 days (unless trimmed by count cap) and NEVER
            # delete external user files or any session currently referenced by an active render job.
            video_ttl = max(max_age_seconds * 2, _RECENT_CACHE_TTL_SECONDS)
            for vid, session in self._videos.items():
                if vid in active_video_ids or session.path.parent.resolve() in active_video_dirs:
                    continue
                if now - session.created_at > video_ttl:
                    expired_video_ids.append(vid)
            if expired_video_ids:
                for vid in expired_video_ids:
                    session = self._videos.pop(vid, None)
                    if session is not None and self._delete_cached_video_dir_if_safe(session):
                        removed += 1
                self._save_recent_videos_locked()

            live_video_dirs = {
                s.path.parent.resolve() for s in self._videos.values() if s.source_kind == "cached"
            } | active_video_dirs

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
            video_ttl = max(max_age_seconds * 2, _RECENT_CACHE_TTL_SECONDS)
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
