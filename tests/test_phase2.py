"""Automated tests for Spec 002 (Phase 2): asset packs, video session reuse, skin switching, and timeline API."""

from __future__ import annotations

from pathlib import Path
import time

from fastapi.testclient import TestClient
from PIL import Image

from app.jobs import JobManager
from app.main import create_app
from app.packs import PackManager, is_safe_pack_name
from tests.test_mvp import _extract_frame_rgb, _make_solid_video


def _make_colored_png(path: Path, rgb: tuple[int, int, int], size: tuple[int, int] = (80, 80)) -> Path:
    img = Image.new("RGBA", size, (*rgb, 255))
    img.save(path, format="PNG")
    return path


def test_pack_manager_safety_listing_and_creation(tmp_path: Path) -> None:
    """AC-1: safe pack names, folder scan, preview resolution, and creating a new pack via API."""
    assert is_safe_pack_name("极简蓝绿主题")
    assert not is_safe_pack_name("../escape")
    assert not is_safe_pack_name("a/b")
    assert not is_safe_pack_name("CON")
    assert not is_safe_pack_name(".hidden")

    packs_dir = tmp_path / "packs"
    pack_a = packs_dir / "主题A"
    pack_a.mkdir(parents=True)
    _make_colored_png(pack_a / "A1.png", (230, 30, 30))

    pack_mgr = PackManager(packs_dir)
    job_mgr = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(job_manager=job_mgr, pack_manager=pack_mgr))

    listed = client.get("/api/packs")
    assert listed.status_code == 200
    packs = listed.json()["packs"]
    assert len(packs) == 1
    assert packs[0]["name"] == "主题A"
    assert packs[0]["codes"] == ["A1"]

    prev = client.get("/api/packs/主题A/preview/A1")
    assert prev.status_code == 200
    assert prev.headers["content-type"].startswith("image/png")

    # Traversal attempt rejected
    bad = client.get("/api/packs/..%2Fescape/preview/A1")
    assert bad.status_code in (400, 404)

    # Create a new pack through POST /api/packs
    green_png = _make_colored_png(tmp_path / "tmp_green.png", (30, 210, 50))
    with green_png.open("rb") as fp:
        created = client.post(
            "/api/packs",
            data={"pack_name": "主题B"},
            files=[("files", ("A1.png", fp, "image/png"))],
        )
    assert created.status_code == 201, created.text
    assert created.json()["pack"]["name"] == "主题B"
    assert (packs_dir / "主题B" / "A1.png").is_file()

    job_mgr.shutdown()


def test_video_session_reuse_and_one_click_pack_skin_switch(tmp_path: Path) -> None:
    """AC-2: upload source video once, render with Pack A (red) then re-export with Pack B (green) without re-uploading."""
    packs_dir = tmp_path / "packs"
    (packs_dir / "红皮肤").mkdir(parents=True)
    (packs_dir / "绿皮肤").mkdir(parents=True)
    _make_colored_png(packs_dir / "红皮肤" / "A1.png", (230, 30, 30), size=(90, 90))
    _make_colored_png(packs_dir / "绿皮肤" / "A1.png", (30, 210, 50), size=(90, 90))

    src_video = _make_solid_video(tmp_path / "src.mp4", width=320, height=240, fps=20, duration_sec=2.0, with_audio=True)

    pack_mgr = PackManager(packs_dir)
    job_mgr = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(job_manager=job_mgr, pack_manager=pack_mgr))

    # 1. Upload source video ONCE to create reusable session
    with src_video.open("rb") as fv:
        up = client.post("/api/videos", files=[("video", ("src.mp4", fv, "video/mp4"))])
    assert up.status_code == 200, up.text
    vdata = up.json()
    video_id = vdata["video_id"]
    assert (vdata["width"], vdata["height"]) == (320, 240)
    assert abs(vdata["duration_ms"] - 2000) <= 150

    stream_resp = client.get(vdata["stream_url"], headers={"Range": "bytes=0-511"})
    assert stream_resp.status_code == 206

    def _run_pack_job(pack_name: str, x: int, y: int) -> Path:
        r = client.post(
            "/api/jobs",
            data={
                "video_id": video_id,
                "pack_name": pack_name,
                "srt_text": "[00:00.200]A1\n[00:01.600]\n",
                "x": str(x),
                "y": str(y),
                "scale_mode": "width",
                "target_width": "80",
            },
        )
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
        out = tmp_path / f"out_{pack_name}.mp4"
        out.write_bytes(client.get(f"/api/jobs/{jid}/output").content)
        return out

    # 2. Render with Pack A (red) at (20, 20)
    red_mp4 = _run_pack_job("红皮肤", 20, 20)
    f_red = _extract_frame_rgb(red_mp4, 0.8, tmp_path / "f_red.png")
    r, g, b = f_red.getpixel((50, 50))
    assert r > 180 and g < 80 and b < 80, f"Expected red pack sticker, got {(r, g, b)}"

    # 3. Switch to Pack B (green) and move to (140, 80) WITHOUT re-uploading video!
    green_mp4 = _run_pack_job("绿皮肤", 140, 80)
    f_green = _extract_frame_rgb(green_mp4, 0.8, tmp_path / "f_green.png")
    # Old spot (50, 50) should be background blue; new spot (170, 110) should be green!
    r0, g0, b0 = f_green.getpixel((50, 50))
    assert b0 > 140 and r0 < 50, f"Old position should be blue background, got {(r0, g0, b0)}"
    r1, g1, b1 = f_green.getpixel((170, 110))
    assert g1 > 160 and r1 < 80, f"New position should be green pack sticker, got {(r1, g1, b1)}"

    # 4. Ensure neither the cached video session NOR the user's packs/ folders were deleted!
    assert job_mgr.get_video_session(video_id) is not None
    assert (packs_dir / "红皮肤" / "A1.png").is_file()
    assert (packs_dir / "绿皮肤" / "A1.png").is_file()

    job_mgr.shutdown()


def test_timeline_parse_api_and_phase2_ui_markers(tmp_path: Path) -> None:
    """AC-3 & AC-4: timeline parse endpoint works for editable table import and index includes Phase 2 controls."""
    client = TestClient(create_app(job_manager=JobManager(work_root=tmp_path / "work"), pack_manager=PackManager(tmp_path / "packs")))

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
    assert "单键空格打轴" in html
    assert "stickerBox" in html
    assert "resizeHandle" in html
    assert "packSelect" in html
