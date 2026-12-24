"""Regression tests for real-world pitfalls discovered during pre-delivery audit."""

from __future__ import annotations

from pathlib import Path
import time

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.assets import AssetCatalog, prepare_asset_cache
from app.jobs import JobManager
from app.main import create_app
from app.models import LayoutConfig
from app.srt_parser import parse_srt_bytes
from tests.test_mvp import _make_solid_video


def test_utf16_notepad_timeline_parses_cleanly() -> None:
    """Windows Notepad UTF-16LE / UTF-16BE files with BOM must decode without garbling."""
    utf16_le = "1\r\n00:00:00,500 --> 00:00:01,500\r\n和弦A\r\n".encode("utf-16")
    res_le = parse_srt_bytes(utf16_le)
    assert [(e.start_ms, e.end_ms, e.code) for e in res_le.events] == [(500, 1500, "和弦A")]

    utf16_be = "[00:01.00]B2\n[00:02.50]\n".encode("utf-16-be")
    res_be = parse_srt_bytes(b"\xfe\xff" + utf16_be, default_end_ms=4000)
    assert [(e.start_ms, e.end_ms, e.code) for e in res_be.events] == [(1000, 2500, "B2")]


def test_exif_rotated_jpg_and_corrupted_image_error(tmp_path: Path) -> None:
    """Phone JPG EXIF rotation is applied upright; broken image files return clear Chinese errors."""
    jpg_path = tmp_path / "phone.jpg"
    img = Image.new("RGB", (100, 40), (20, 200, 20))
    exif = img.getexif()
    exif[274] = 6  # Rotate 90 CW -> upright 40x100
    img.save(jpg_path, exif=exif)

    cat = AssetCatalog.from_directory(tmp_path)
    cache = prepare_asset_cache(cat, ["phone"], LayoutConfig(scale_mode="ratio", scale_ratio=1.0))
    assert (cache.canvas_width, cache.canvas_height) == (40, 100)

    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not a real png image")
    cat2 = AssetCatalog.from_directory(tmp_path)
    with pytest.raises(ValueError, match="broken.png"):
        prepare_asset_cache(cat2, ["broken"], LayoutConfig())


def test_empty_assets_empty_hidden_ratio_and_input_cleanup(tmp_path: Path) -> None:
    """Browser empty-assets placeholder & blank unused scale_ratio must not trigger HTTP 422; temp inputs are reclaimed."""
    src_video = _make_solid_video(tmp_path / "src.mp4", width=240, height=180, fps=15, duration_sec=1.0, with_audio=False)
    manager = JobManager(work_root=tmp_path / "jobs")
    client = TestClient(create_app(job_manager=manager))

    with src_video.open("rb") as fv:
        resp = client.post(
            "/api/jobs",
            data={"x": "10", "y": "10", "scale_mode": "width", "scale_ratio": "", "target_width": "100"},
            files=[
                ("video", ("src.mp4", fv, "video/mp4")),
                ("srt", ("t.lrc", b"[00:00.20]missing_one\n", "text/plain")),
                ("assets", ("", b"", "application/octet-stream")),
            ],
        )

    assert resp.status_code == 202, resp.text
    job_id = resp.json()["job_id"]

    deadline = time.time() + 20.0
    final_data = None
    while time.time() < deadline:
        final_data = client.get(f"/api/jobs/{job_id}").json()
        if final_data["status"] in ("completed", "failed"):
            break
        time.sleep(0.1)

    assert final_data is not None and final_data["status"] == "completed", final_data
    assert final_data["missing_codes"] == ["missing_one"]

    # Verify uploaded input video & assets dir were cleaned up immediately while output MP4 remains
    job_dir = tmp_path / "jobs" / f"job_{job_id}"
    assert not any(job_dir.glob("input_*")), "Source upload should be reclaimed after render"
    assert not (job_dir / "assets").exists(), "Temp assets dir should be reclaimed after render"
    assert (job_dir / f"output_{job_id}.mp4").is_file()

    manager.shutdown()
