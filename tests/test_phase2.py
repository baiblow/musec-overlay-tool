"""Automated tests for asset folder sessions, video session reuse, skin switching, and timeline API (Spec 006)."""

from __future__ import annotations

import json
from pathlib import Path
import time

from fastapi.testclient import TestClient
from PIL import Image

from app.jobs import JobManager
from app.main import create_app
from tests.test_mvp import _extract_frame_rgb, _make_solid_video


def _make_colored_png(path: Path, rgb: tuple[int, int, int], size: tuple[int, int] = (80, 80)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", size, (*rgb, 255))
    img.save(path, format="PNG")
    return path


def _make_colored_gif(path: Path, rgb: tuple[int, int, int], size: tuple[int, int] = (80, 80)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", size, (*rgb, 255))
    img.save(path, format="GIF")
    return path


def test_asset_folder_session_scan_refresh_and_preview_security(tmp_path: Path) -> None:
    """Spec 006 AC-5: controlled folder_id scanning, revision updates, no-cache preview, and traversal rejection."""
    folder = tmp_path / "theme_a"
    _make_colored_png(folder / "A1.png", (230, 30, 30))
    _make_colored_gif(folder / "sub" / "B2.gif", (20, 200, 80))
    (folder / ".hidden").mkdir(parents=True)
    _make_colored_png(folder / ".hidden" / "SECRET.png", (10, 10, 10))
    (folder / "note.txt").write_text("ignore me", encoding="utf-8")

    job_mgr = JobManager(work_root=tmp_path / "work")
    session = job_mgr.register_asset_folder(folder)
    client = TestClient(create_app(job_manager=job_mgr))

    scanned = client.post(f"/api/asset-folders/{session.folder_id}/refresh")
    assert scanned.status_code == 200, scanned.text
    payload = scanned.json()
    assert payload["folder_name"] == "theme_a"
    assert payload["asset_count"] == 2
    assert {a["code"] for a in payload["assets"]} == {"A1", "B2"}
    assert all({"code", "filename", "rel_path", "is_gif"} <= set(a.keys()) for a in payload["assets"])
    rev1 = payload["revision"]

    prev = client.get(f"/api/asset-folders/{session.folder_id}/preview/A1")
    assert prev.status_code == 200
    assert prev.headers["content-type"].startswith("image/png")
    assert "no-cache" in prev.headers.get("cache-control", "").lower()

    # Traversal and unknown folder rejected
    assert client.get(f"/api/asset-folders/{session.folder_id}/preview/..%2FA1").status_code == 404
    assert client.post("/api/asset-folders/nonexistent12/refresh").status_code == 404

    # Adding a new file updates revision immediately
    _make_colored_png(folder / "C3.png", (40, 40, 220))
    scanned2 = client.post(f"/api/asset-folders/{session.folder_id}/refresh").json()
    assert scanned2["asset_count"] == 3
    assert scanned2["revision"] != rev1

    job_mgr.shutdown()


def test_video_session_reuse_folder_switch_exclude_and_override(tmp_path: Path) -> None:
    """Spec 006 AC-5: zero-reupload folder switching, single-item exclusion, and manual override."""
    folder_red = tmp_path / "红主题"
    folder_green = tmp_path / "绿主题"
    _make_colored_png(folder_red / "A1.png", (230, 30, 30), size=(90, 90))
    _make_colored_png(folder_green / "A1.png", (30, 210, 50), size=(90, 90))
    _make_colored_gif(folder_green / "sub" / "B2.gif", (240, 220, 20), size=(90, 90))

    override_blue = _make_colored_png(tmp_path / "A1.png", (20, 60, 240), size=(90, 90))
    src_video = _make_solid_video(tmp_path / "src.mp4", width=320, height=240, fps=20, duration_sec=2.0, with_audio=True)

    job_mgr = JobManager(work_root=tmp_path / "work")
    sess_red = job_mgr.register_asset_folder(folder_red)
    sess_green = job_mgr.register_asset_folder(folder_green)
    client = TestClient(create_app(job_manager=job_mgr))

    with src_video.open("rb") as fv:
        up = client.post("/api/videos", files=[("video", ("src.mp4", fv, "video/mp4"))])
    assert up.status_code == 200, up.text
    vdata = up.json()
    video_id = vdata["video_id"]
    assert (vdata["width"], vdata["height"]) == (320, 240)
    assert client.get(vdata["stream_url"], headers={"Range": "bytes=0-511"}).status_code == 206

    def _run_folder_job(
        folder_id: str,
        x: int,
        y: int,
        *,
        excluded: list[str] | None = None,
        extra_png: Path | None = None,
        tag: str,
    ) -> Path:
        data = {
            "video_id": video_id,
            "asset_folder_id": folder_id,
            "srt_text": "[00:00.200]A1\n[00:01.600]\n",
            "x": str(x),
            "y": str(y),
            "scale_mode": "width",
            "target_width": "80",
        }
        if excluded:
            data["excluded_codes"] = json.dumps(excluded)
        files = None
        if extra_png is not None:
            files = [("assets", (extra_png.name, extra_png.read_bytes(), "image/png"))]
        r = client.post("/api/jobs", data=data, files=files)
        assert r.status_code == 202, r.text
        jid = r.json()["job_id"]
        deadline = time.time() + 25.0
        st = None
        while time.time() < deadline:
            st = client.get(f"/api/jobs/{jid}").json()
            if st["status"] in ("completed", "failed"):
                break
            time.sleep(0.1)
        assert st is not None and st["status"] == "completed", st
        out = tmp_path / f"out_{tag}.mp4"
        out.write_bytes(client.get(f"/api/jobs/{jid}/output").content)
        return out

    # 1. Pure folder A (red)
    red_mp4 = _run_folder_job(sess_red.folder_id, 20, 20, tag="red")
    f_red = _extract_frame_rgb(red_mp4, 0.8, tmp_path / "f_red.png")
    r, g, b = f_red.getpixel((50, 50))
    assert r > 180 and g < 80 and b < 80, f"Expected red sticker, got {(r, g, b)}"

    # 2. Switch to folder B (green) without re-uploading video
    green_mp4 = _run_folder_job(sess_green.folder_id, 140, 80, tag="green")
    f_green = _extract_frame_rgb(green_mp4, 0.8, tmp_path / "f_green.png")
    r0, g0, b0 = f_green.getpixel((50, 50))
    assert b0 > 140 and r0 < 50
    r1, g1, b1 = f_green.getpixel((170, 110))
    assert g1 > 160 and r1 < 80

    # 3. Exclude A1 -> renders blank blue background
    excl_mp4 = _run_folder_job(sess_green.folder_id, 20, 20, excluded=["A1"], tag="excluded")
    f_excl = _extract_frame_rgb(excl_mp4, 0.8, tmp_path / "f_excl.png")
    re_, ge_, be_ = f_excl.getpixel((50, 50))
    assert be_ > 140 and re_ < 50 and ge_ < 80

    # 4. Manual + override beats folder image
    ovr_mp4 = _run_folder_job(sess_green.folder_id, 20, 20, extra_png=override_blue, tag="override")
    f_ovr = _extract_frame_rgb(ovr_mp4, 0.8, tmp_path / "f_ovr.png")
    ro, go, bo = f_ovr.getpixel((50, 50))
    assert bo > 180 and go < 90 and ro < 60, f"Expected blue override, got {(ro, go, bo)}"

    # Original user folders MUST stay untouched
    assert (folder_red / "A1.png").is_file()
    assert (folder_green / "A1.png").is_file()
    assert (folder_green / "sub" / "B2.gif").is_file()
    assert job_mgr.get_video_session(video_id) is not None

    job_mgr.shutdown()


def test_timeline_parse_api_and_ui_markers(tmp_path: Path) -> None:
    """Timeline parse endpoint works and index exposes new UI-3 controls without packs."""
    jm = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(job_manager=jm))

    parsed = client.post(
        "/api/timeline/parse",
        data={"srt_text": "[00:00.50]A1\n[00:01.50]\n[00:02.00]B2\n", "default_end_ms": "5000"},
    )
    assert parsed.status_code == 200
    events = parsed.json()["events"]
    assert [(e["start_ms"], e["end_ms"], e["code"]) for e in events] == [
        (500, 1500, "A1"),
        (2000, 5000, "B2"),
    ]

    html = client.get("/").text
    assert "图片素材" in html
    assert "refreshAssetsBtn" in html
    assert "importFolderBtn" in html
    assert "addAssetsBtn" in html
    assert "windowControls" in html
    assert "stickerBox" in html
    assert "resizeHandle" in html
    assert "compactRenderBtn" in html
    assert "unsavedCloseDialog" in html
    assert "recentVideosDrawer" in html
    assert "recentVideosSubmenu" in html
    jm.shutdown()


def test_recent_videos_persistence_cap_missing_cleanup_and_safe_delete(tmp_path: Path) -> None:
    """Spec 007 AC-2/AC-3: external zero-copy bookmark persists, missing drops cleanly, cached caps at 5, never deletes user files."""
    ext_video = _make_solid_video(tmp_path / "external_clip.mp4", width=160, height=120, fps=10, duration_sec=0.5, with_audio=False)
    work_dir = tmp_path / "work"

    jm1 = JobManager(work_root=work_dir)
    ext_sess = jm1.register_external_video(ext_video)
    assert ext_sess.source_kind == "external"
    # Re-registering same resolved path reuses video_id instead of duplicating
    ext_sess_again = jm1.register_external_video(ext_video)
    assert ext_sess_again.video_id == ext_sess.video_id

    # Register 6 cached uploads -> cap at MAX_CACHED_RECENT_VIDEOS (5) and prune oldest dir
    cached_ids: list[str] = []
    cached_paths: list[Path] = []
    for idx in range(6):
        vid, vpath = jm1.allocate_video_path(f"cached_{idx}.mp4")
        vpath.write_bytes(ext_video.read_bytes())
        jm1.register_video_session(vid, f"cached_{idx}.mp4", vpath)
        cached_ids.append(vid)
        cached_paths.append(vpath)
    assert not cached_paths[0].exists(), "Oldest cached video over limit 5 must be pruned"
    assert cached_paths[-1].exists()
    jm1.shutdown()

    # Restart simulation: new JobManager restores history from recent_videos.json
    jm2 = JobManager(work_root=work_dir)
    client = TestClient(create_app(job_manager=jm2))
    listed = client.get("/api/recent-videos").json()["videos"]
    ids_restored = {v["video_id"] for v in listed}
    assert ext_sess.video_id in ids_restored
    assert cached_ids[-1] in ids_restored
    assert cached_ids[0] not in ids_restored

    # Deleting external history MUST NEVER delete user's original video file!
    del_resp = client.delete(f"/api/recent-videos/{ext_sess.video_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["removed"] is True
    assert ext_video.is_file(), "User original video file must NEVER be deleted"

    # Re-register then remove original file -> activate returns 404 recent_video_missing & cleans history
    ext_sess2 = jm2.register_external_video(ext_video)
    ext_video.unlink()
    act = client.post(f"/api/recent-videos/{ext_sess2.video_id}/activate")
    assert act.status_code == 404
    assert act.json().get("error_code") == "recent_video_missing"
    assert all(v["video_id"] != ext_sess2.video_id for v in client.get("/api/recent-videos").json()["videos"])

    # Clear all remaining cached history
    clr = client.delete("/api/recent-videos")
    assert clr.status_code == 200
    assert clr.json()["videos"] == []
    jm2.shutdown()

