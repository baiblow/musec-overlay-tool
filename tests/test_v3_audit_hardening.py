"""Regression tests for Spec 008 (V3-01..V3-04 + G2-01..G2-10 full hardening)."""

from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.assets import AssetCatalog, DirectoryAssetSource, _open_image_safe, prepare_asset_cache
from app.jobs import JobManager
from app.main import create_app
from app.models import LayoutConfig, TimelineEvent
from app.renderer import probe_video, render_overlay_video
from app.runtime import get_web_dir, resolve_ffmpeg
import run as run_mod
from tests.test_mvp import _extract_frame_rgb, _make_solid_video


def _make_png(path: Path, rgb: tuple[int, int, int], size: tuple[int, int] = (64, 64)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", size, (*rgb, 255)).save(path, format="PNG")
    return path


def _make_gif(path: Path, rgb: tuple[int, int, int], size: tuple[int, int] = (64, 64)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", size, (*rgb, 255)).save(path, format="GIF")
    return path


def test_v3_01_asset_folder_preview_uses_cached_scan_without_rescanning(tmp_path: Path) -> None:
    """V3-01: preview requests hit cached_mapping in O(1) without calling DirectoryAssetSource.list_files."""
    folder = tmp_path / "big_pack"
    for i in range(15):
        _make_png(folder / f"C{i}.png", (20 + i * 10, 100, 180))

    jm = JobManager(work_root=tmp_path / "work")
    sess = jm.register_asset_folder(folder)
    scanned = jm.scan_asset_folder(sess.folder_id)
    assert scanned is not None and scanned["asset_count"] == 15

    client = TestClient(create_app(job_manager=jm))
    with patch.object(DirectoryAssetSource, "list_files", autospec=True, wraps=DirectoryAssetSource.list_files) as spy:
        for i in range(10):
            resp = client.get(f"/api/asset-folders/{sess.folder_id}/preview/C{i}")
            assert resp.status_code == 200
        assert spy.call_count == 0, f"Expected 0 rescans on warm cache, got {spy.call_count}"

        # Unknown code on warm cache also does not trigger full rescan
        assert client.get(f"/api/asset-folders/{sess.folder_id}/preview/NO_SUCH_CODE").status_code == 404
        assert spy.call_count == 0

        # If a cached file vanishes and is replaced by another extension, fallback rescan recovers it once
        (folder / "C0.png").unlink()
        _make_gif(folder / "C0.gif", (240, 20, 20))
        resp_gif = client.get(f"/api/asset-folders/{sess.folder_id}/preview/C0")
        assert resp_gif.status_code == 200
        assert resp_gif.headers["content-type"].startswith("image/gif")
        assert spy.call_count == 1

    jm.shutdown()


def test_v3_03_folder_exclude_and_override_zero_copy_no_full_dir_copy(tmp_path: Path) -> None:
    """V3-03: excluding or overriding 1 asset never copies the whole folder into work_dir."""
    folder = tmp_path / "assets_folder"
    _make_png(folder / "A1.png", (230, 30, 30), size=(80, 80))
    _make_png(folder / "B2.png", (30, 220, 50), size=(80, 80))
    for i in range(8):
        _make_png(folder / f"UNUSED_{i}.png", (100, 100, 100), size=(80, 80))

    override_a1 = _make_png(tmp_path / "A1.png", (20, 60, 240), size=(80, 80))
    src_video = _make_solid_video(tmp_path / "src.mp4", width=240, height=180, fps=15, duration_sec=1.2, with_audio=False)

    jm = JobManager(work_root=tmp_path / "work")
    sess = jm.register_asset_folder(folder)
    client = TestClient(create_app(job_manager=jm))

    captured: dict = {}
    orig_submit = jm.submit_render_job

    def _spy_submit(*args, **kwargs):
        captured.update(kwargs)
        override_dir = kwargs.get("override_assets_dir")
        captured["override_files"] = sorted(p.name for p in override_dir.iterdir()) if override_dir else []
        captured["work_assets_exists"] = (kwargs["work_dir"] / "assets").exists()
        return orig_submit(*args, **kwargs)

    with patch.object(jm, "submit_render_job", side_effect=_spy_submit):
        resp = client.post(
            "/api/jobs",
            data={
                "asset_folder_id": sess.folder_id,
                "excluded_codes": json.dumps(["B2"]),
                "srt_text": "[00:00.100]A1\n[00:00.600]B2\n",
                "x": "20",
                "y": "20",
                "scale_mode": "width",
                "target_width": "80",
            },
            files=[
                ("video", ("src.mp4", src_video.read_bytes(), "video/mp4")),
                ("assets", ("A1.png", override_a1.read_bytes(), "image/png")),
            ],
        )
    assert resp.status_code == 202, resp.text
    assert captured["assets_dir"].resolve() == folder.resolve()
    assert captured["cleanup_assets_after"] is False
    assert captured["work_assets_exists"] is False
    assert captured["override_files"] == ["A1.png"]
    assert captured["excluded_codes"] == {"b2"}

    jid = resp.json()["job_id"]
    deadline = time.time() + 20.0
    st = None
    while time.time() < deadline:
        st = client.get(f"/api/jobs/{jid}").json()
        if st["status"] in ("completed", "failed"):
            break
        time.sleep(0.05)
    assert st is not None and st["status"] == "completed", st
    assert "B2" in st["missing_codes"]

    out_mp4 = tmp_path / "out_layered.mp4"
    out_mp4.write_bytes(client.get(f"/api/jobs/{jid}/output").content)
    # t=0.35s should show blue override A1 (not red folder A1)
    rgb_a1 = _extract_frame_rgb(out_mp4, 0.35, tmp_path / "f_a1.png").getpixel((50, 50))
    assert rgb_a1[2] > 180 and rgb_a1[0] < 60, f"Expected blue override A1, got {rgb_a1}"
    # Original user folder completely untouched
    assert (folder / "B2.png").is_file()
    assert (folder / "UNUSED_7.png").is_file()
    jm.shutdown()


def test_v3_04_all_deletions_run_outside_lock_and_browser_reupload_dedups(tmp_path: Path) -> None:
    """V3-04: none of the 5 rmtree paths hold self._lock; duplicate browser upload reuses cached session."""
    src_a = _make_solid_video(tmp_path / "same.mp4", width=160, height=120, fps=10, duration_sec=0.4, with_audio=False)
    jm = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(job_manager=jm))

    lock_held_during_rmtree: list[bool] = []
    real_rmtree = shutil.rmtree

    def _checked_rmtree(path, *args, **kwargs):
        acquired = jm._lock.acquire(blocking=False)
        if acquired:
            jm._lock.release()
        lock_held_during_rmtree.append(not acquired)
        return real_rmtree(path, *args, **kwargs)

    with patch("app.jobs.shutil.rmtree", side_effect=_checked_rmtree):
        # 1. Duplicate browser upload of same filename + content reuses video_id & deletes extra dir outside lock
        r1 = client.post("/api/videos", files=[("video", ("same.mp4", src_a.read_bytes(), "video/mp4"))])
        r2 = client.post("/api/videos", files=[("video", ("same.mp4", src_a.read_bytes(), "video/mp4"))])
        assert r1.status_code == 200 and r2.status_code == 200
        assert r1.json()["video_id"] == r2.json()["video_id"]
        assert len(client.get("/api/recent-videos").json()["videos"]) == 1
        assert len(list(jm.videos_root.iterdir())) == 1

        # 2. Exceed MAX_CACHED_RECENT_VIDEOS (5) -> trim outside lock
        vids = [r1.json()["video_id"]]
        for i in range(5):
            resp = client.post("/api/videos", files=[("video", (f"v_{i}.mp4", src_a.read_bytes(), "video/mp4"))])
            assert resp.status_code == 200
            vids.append(resp.json()["video_id"])

        # 3. Remove one cached video -> outside lock
        assert client.delete(f"/api/recent-videos/{vids[1]}").status_code == 200

        # 4. Activate vanished cached video -> outside lock
        vanish_id = vids[2]
        vanish_sess = jm.get_video_session(vanish_id)
        assert vanish_sess is not None
        vanish_sess.path.unlink()
        assert client.post(f"/api/recent-videos/{vanish_id}/activate").status_code == 404

        # 5. Expire a finished job and clean up -> outside lock
        jid, jdir = jm.allocate_job_dir()
        with jm._lock:
            from app.models import JobRecord
            jm._jobs[jid] = JobRecord(job_id=jid, work_dir=jdir, status="completed")
            jm._created_at[jid] = time.time() - 7200
        assert jm.cleanup_expired_jobs(max_age_seconds=3600) >= 1

        # 6. Clear remaining recent videos -> outside lock
        assert client.delete("/api/recent-videos").status_code == 200

    assert len(lock_held_during_rmtree) >= 5
    assert not any(lock_held_during_rmtree), f"shutil.rmtree was called while holding _lock: {lock_held_during_rmtree}"
    jm.shutdown()


def test_g2_05_external_video_modified_on_disk_reprobes_automatically(tmp_path: Path) -> None:
    """G2-05: overwriting an external bookmarked video triggers re-probe on re-pick and activate."""
    clip = _make_solid_video(tmp_path / "editable.mp4", width=160, height=120, fps=10, duration_sec=0.5, with_audio=False)
    jm = JobManager(work_root=tmp_path / "work")

    s1 = jm.register_external_video(clip)
    assert (s1.info.width, s1.info.height) == (160, 120)

    # Replace file in-place with different dimensions & bumped mtime
    _make_solid_video(clip, width=320, height=240, fps=10, duration_sec=1.0, with_audio=False)
    st = clip.stat()
    os.utime(clip, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))

    s2 = jm.activate_recent_video(s1.video_id)
    assert s2 is not None
    assert (s2.info.width, s2.info.height) == (320, 240)
    assert s2.info.duration_ms >= 900

    # Replace again and verify register_external_video also updates metadata while keeping video_id
    _make_solid_video(clip, width=200, height=140, fps=10, duration_sec=0.6, with_audio=False)
    st2 = clip.stat()
    os.utime(clip, ns=(st2.st_atime_ns, st2.st_mtime_ns + 5_000_000_000))
    s3 = jm.register_external_video(clip)
    assert s3.video_id == s1.video_id
    assert (s3.info.width, s3.info.height) == (200, 140)
    jm.shutdown()


def test_g2_02_and_g2_03_pts_offset_short_audio_and_attached_pic_mkv(tmp_path: Path) -> None:
    """G2-02 & G2-03: PTS-offset short-audio video keeps full length; leading attached_pic cover is skipped."""
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None

    # G2-03: MKV with 100x100 attached_pic cover in stream 0 and 320x240 video in stream 1
    main_mp4 = _make_solid_video(tmp_path / "main.mp4", width=320, height=240, fps=20, duration_sec=1.0, with_audio=False)
    cover_jpg = tmp_path / "cover.jpg"
    Image.new("RGB", (100, 100), (255, 0, 0)).save(cover_jpg)
    cover_mkv = tmp_path / "cover_first.mkv"
    subprocess.run(
        [
            str(ffmpeg), "-y", "-loglevel", "error",
            "-i", str(cover_jpg), "-i", str(main_mp4),
            "-map", "0:v", "-map", "1:v",
            "-c:v:0", "mjpeg", "-disposition:v:0", "attached_pic",
            "-c:v:1", "copy",
            str(cover_mkv),
        ],
        check=True,
    )
    info_cover = probe_video(cover_mkv)
    assert (info_cover.width, info_cover.height) == (320, 240)
    assert info_cover.video_stream_index == 1

    # Also verify explicit attached_pic=1 leading stream in ffprobe JSON is skipped even when default=1
    fake_attached = json.dumps(
        {
            "streams": [
                {
                    "index": 0,
                    "codec_type": "video",
                    "codec_name": "mjpeg",
                    "width": 100,
                    "height": 100,
                    "avg_frame_rate": "0/0",
                    "r_frame_rate": "90000/1",
                    "disposition": {"attached_pic": 1, "default": 1},
                },
                {
                    "index": 1,
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 640,
                    "height": 360,
                    "avg_frame_rate": "30/1",
                    "r_frame_rate": "30/1",
                    "duration": "2.0",
                    "disposition": {"attached_pic": 0, "default": 0},
                },
            ],
            "format": {"duration": "2.0"},
        }
    )
    with patch("app.renderer.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout=fake_attached, stderr="")):
        info_attached = probe_video(cover_mkv)
    assert (info_attached.width, info_attached.height) == (640, 360)
    assert info_attached.video_stream_index == 1

    sticker = _make_png(tmp_path / "S.png", (230, 30, 30), size=(40, 40))
    cache = prepare_asset_cache(AssetCatalog({"s": sticker}), ["S"], LayoutConfig(x=10, y=10))
    out_cover = tmp_path / "out_cover.mp4"
    render_overlay_video(cover_mkv, [TimelineEvent(1, 100, 900, "S")], cache, LayoutConfig(x=10, y=10), out_cover, video_info=info_cover)
    out_cover_info = probe_video(out_cover)
    assert (out_cover_info.width, out_cover_info.height) == (320, 240)

    # G2-02: 3s video delayed by +0.5s PTS with shorter 1.5s audio MUST NOT be truncated to ~1s
    offset_mkv = tmp_path / "offset_short_audio.mkv"
    subprocess.run(
        [
            str(ffmpeg), "-y", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=green:s=160x120:d=3:r=20",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1.5",
            "-filter_complex", "[0:v]setpts=PTS+0.5/TB[v]",
            "-map", "[v]", "-map", "1:a",
            "-c:v", "libx264", "-c:a", "aac",
            str(offset_mkv),
        ],
        check=True,
    )
    info_off = probe_video(offset_mkv)
    out_off = tmp_path / "out_offset_short.mp4"
    empty_cache = prepare_asset_cache(AssetCatalog({}), [], LayoutConfig())
    render_overlay_video(offset_mkv, [], empty_cache, LayoutConfig(), out_off, video_info=info_off)
    out_off_info = probe_video(out_off)
    assert out_off_info.duration_ms >= 2700, f"Output video was prematurely truncated: {out_off_info.duration_ms}ms"


def test_g2_07_ffprobe_timeout_and_decompression_bomb_errors(tmp_path: Path) -> None:
    """G2-07: ffprobe timeout and Pillow DecompressionBombError emit friendly Chinese messages."""
    dummy_vid = tmp_path / "slow.mp4"
    dummy_vid.write_bytes(b"0")
    with patch("app.renderer.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd=["ffprobe"], timeout=30)):
        with pytest.raises(RuntimeError, match="超时"):
            probe_video(dummy_vid)

    dummy_img = tmp_path / "huge.png"
    dummy_img.write_bytes(b"0")
    with patch("app.assets.Image.open", side_effect=Image.DecompressionBombError("too big")):
        with pytest.raises(ValueError, match="分辨率过大"):
            _open_image_safe(dummy_img)


def test_g2_01_v3_02_g2_04_g2_07_desktop_api_hardening(tmp_path: Path) -> None:
    """G2-01/V3-02/G2-04/G2-07: reset saved path, multi-monitor restore top, Win+Up RestoreBounds, OSError guard."""
    jm = JobManager(work_root=tmp_path / "w")
    api = run_mod.DesktopApi(jm)
    target_lrc = tmp_path / "project_a.lrc"
    fake_win = SimpleNamespace(create_file_dialog=lambda *a, **kw: (str(target_lrc),))
    api.bind_window(fake_win)
    fake_wv = SimpleNamespace(FileDialog=SimpleNamespace(SAVE=1, FOLDER=2))

    # G2-01: save project A -> reset_saved_timeline_path -> quick save refuses silent overwrite!
    with patch.dict(sys.modules, {"webview": fake_wv}):
        res1 = api.save_text_file("project_a.lrc", "[00:00.00]A1\n", None)
    assert res1["saved"] is True
    assert "A1" in target_lrc.read_text(encoding="utf-8")

    assert api.reset_saved_timeline_path() == {"ok": True}
    quick = api.save_text_to_saved_path("[00:00.00]B2\n", None)
    assert quick["saved"] is False and quick.get("needs_dialog") is True
    assert "A1" in target_lrc.read_text(encoding="utf-8") and "B2" not in target_lrc.read_text(encoding="utf-8")

    # V3-02: negative Y top-positioned secondary display restore coordinate is NOT clamped to 0
    assert run_mod._compute_restore_top_from_maximize(-900, -1080) == -916
    assert run_mod._compute_restore_top_from_maximize(-1075, -1080) == -1080
    assert run_mod._compute_restore_top_from_maximize(10, 0) == 0

    # V3-02: window_start_drag no longer calls cross-thread Screen.FromControl(form)
    run_src = Path(run_mod.__file__).read_text(encoding="utf-8")
    drag_section = run_src.split("def window_start_drag", 1)[1].split("def window_start_resize", 1)[0]
    assert "Screen.FromControl" not in drag_section
    assert "_get_working_area_for_point" in drag_section

    # G2-04: Win+Up maximize (WindowState == Maximized) preserves RestoreBounds instead of fullscreen Bounds
    class _Rect:
        def __init__(self, x, y, w, h):
            self.X, self.Y, self.Width, self.Height = x, y, w, h

    fake_form = SimpleNamespace(
        WindowState="Maximized",
        Bounds=_Rect(0, 0, 1920, 1080),
        RestoreBounds=_Rect(120, 90, 1280, 760),
    )
    fake_win2 = SimpleNamespace(native=fake_form)
    api.bind_window(fake_win2)
    api._invoke_ui = lambda fn: fn()  # type: ignore[method-assign]

    fake_drawing = SimpleNamespace(Rectangle=_Rect, Point=lambda x, y: (x, y))
    fake_winforms = SimpleNamespace(
        FormWindowState=SimpleNamespace(Normal="Normal", Maximized="Maximized"),
        Screen=SimpleNamespace(
            FromControl=lambda _f: SimpleNamespace(WorkingArea=_Rect(0, 0, 1920, 1040)),
            FromPoint=lambda _pt: SimpleNamespace(WorkingArea=_Rect(0, 0, 1920, 1040)),
        ),
    )
    fake_sys_pkg = SimpleNamespace(Drawing=fake_drawing, Windows=SimpleNamespace(Forms=fake_winforms))
    with patch.dict(
        sys.modules,
        {
            "System": fake_sys_pkg,
            "System.Drawing": fake_drawing,
            "System.Windows": fake_sys_pkg.Windows,
            "System.Windows.Forms": fake_winforms,
        },
    ):
        assert api._apply_working_area_maximize() is True
    assert api._normal_bounds == (120, 90, 1280, 760)
    assert (fake_form.Bounds.Width, fake_form.Bounds.Height) == (1920, 1040)

    # G2-07: save_text_file & save_job_output return friendly error dicts on OSError
    api.bind_window(fake_win)
    with patch.dict(sys.modules, {"webview": fake_wv}), patch.object(Path, "write_text", side_effect=PermissionError("locked")):
        err_txt = api.save_text_file("locked.lrc", "[00:00.00]A1\n", None)
    assert err_txt["saved"] is False and "保存时间轴失败" in err_txt["error"]

    out_file = tmp_path / "done.mp4"
    out_file.write_bytes(b"mp4")
    from app.models import JobRecord
    with jm._lock:
        jm._jobs["job1"] = JobRecord(job_id="job1", work_dir=tmp_path, status="completed", output_path=out_file)
    with patch.dict(sys.modules, {"webview": fake_wv}), patch("run.shutil.copy2", side_effect=PermissionError("in use")):
        err_mp4 = api.save_job_output("job1")
    assert err_mp4["saved"] is False and "保存成品视频失败" in err_mp4["error"]
    jm.shutdown()


def test_g2_09_and_g2_10_utf16_layout_meta_zero_duration_shutdown_origin_and_frontend_contracts(tmp_path: Path) -> None:
    """G2-09/G2-10: UTF-16 layout_meta parsed server-side, default_end_ms<=0 safe, shutdown CSRF blocked, docs clean."""
    jm = JobManager(work_root=tmp_path / "w")
    shutdown_called = {"n": 0}
    client = TestClient(
        create_app(
            job_manager=jm,
            shutdown_callback=lambda: shutdown_called.__setitem__("n", shutdown_called["n"] + 1),
            can_shutdown=True,
        )
    )

    # G2-09b: UTF-16LE .lrc file with [gvmtct-layout:...] header
    lrc_utf16 = "[gvmtct-layout:x=88,y=66,mode=width,ratio=1.0,w=320,h=220]\n[00:00.50]A1\n".encode("utf-16")
    r_utf16 = client.post(
        "/api/timeline/parse",
        files=[("srt", ("utf16.lrc", lrc_utf16, "text/plain"))],
        data={"default_end_ms": "0"},  # G2-10a: <=0 must be treated as None, NOT drop events!
    )
    assert r_utf16.status_code == 200
    body = r_utf16.json()
    assert len(body["events"]) == 1 and body["events"][0]["code"] == "A1"
    assert body["layout_meta"] == {"x": 88, "y": 66, "mode": "width", "ratio": 1.0, "w": 320, "h": 220}

    # G2-10b: /api/shutdown rejects cross-site Origin / Sec-Fetch-Site and allows same-origin
    assert client.post("/api/shutdown", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/shutdown", headers={"Origin": "http://127.0.0.1:9999", "Host": "127.0.0.1:8000"}).status_code == 403
    assert client.post("/api/shutdown", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert shutdown_called["n"] == 0
    assert (
        client.post(
            "/api/shutdown",
            headers={"Origin": "http://127.0.0.1:8000", "Host": "127.0.0.1:8000", "Sec-Fetch-Site": "same-origin"},
        ).status_code
        == 200
    )

    # Frontend & packaging contracts
    web_dir = get_web_dir()
    js = (web_dir / "app.js").read_text(encoding="utf-8")
    portable_py = (web_dir.parent / "packaging" / "build_portable.py").read_text(encoding="utf-8")
    assert "reset_saved_timeline_path" in js
    assert "clearSavedTimelineTarget" in js
    assert "resolveEffectiveTimeline" in js
    assert "referencedNorm" in js
    assert "pollSeq" in js
    assert "setInterval(() => pollJob" not in js
    assert "VIDEO_EXTS" in js
    assert "data.layout_meta" in js
    for legacy_label in ("文件(F)", "打开源视频(O)", "退出本地服务(Q)", "编辑(E)", "视图(V)", "帮助(H)"):
        assert legacy_label not in js, f"Legacy menu text left in app.js: {legacy_label}"
        assert legacy_label not in portable_py, f"Legacy menu text left in build_portable.py: {legacy_label}"
    jm.shutdown()
