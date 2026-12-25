"""Regression tests for Spec 004 Batch 3 + Spec 006 HTTP API layer."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import threading

from fastapi.testclient import TestClient
from PIL import Image

from app.jobs import JobManager
from app.main import create_app


def _png_bytes(rgb: tuple[int, int, int]) -> bytes:
    buf = BytesIO()
    Image.new("RGBA", (32, 32), (*rgb, 255)).save(buf, format="PNG")
    return buf.getvalue()


def test_b3_01_timeline_parse_preserve_clear_points_and_explicit_end(tmp_path: Path) -> None:
    """B3-01: default parse omits clear rows; preserve_clear_points=1 keeps clear rows & explicit_end."""
    jm = JobManager(work_root=tmp_path / "w")
    client = TestClient(create_app(job_manager=jm))
    lrc = "[00:00.50]A1\n[00:01.50]\n[00:02.00]B2\n"

    r_default = client.post("/api/timeline/parse", data={"srt_text": lrc, "default_end_ms": "5000"})
    assert r_default.status_code == 200
    assert [(e["start_ms"], e["end_ms"], e["code"]) for e in r_default.json()["events"]] == [
        (500, 1500, "A1"),
        (2000, 5000, "B2"),
    ]

    r_keep = client.post(
        "/api/timeline/parse",
        data={"srt_text": lrc, "default_end_ms": "5000", "preserve_clear_points": "1"},
    )
    assert r_keep.status_code == 200
    assert [(e["start_ms"], e["end_ms"], e["code"], e["explicit_end"]) for e in r_keep.json()["events"]] == [
        (500, 1500, "A1", False),
        (1500, 2000, "", False),
        (2000, 5000, "B2", False),
    ]

    srt = "1\n00:00:00,400 --> 00:00:01,600\nA1\n"
    r_srt = client.post("/api/timeline/parse", data={"srt_text": srt, "preserve_clear_points": "1"})
    assert r_srt.status_code == 200
    assert r_srt.json()["events"][0]["explicit_end"] is True
    jm.shutdown()


def test_b3_02_asset_folder_revision_nocache_preview_and_expired_code(tmp_path: Path) -> None:
    """Spec 006: /api/asset-folders exposes revision, preview sends no-cache, expired folder_id returns 400 error_code."""
    folder = tmp_path / "assets"
    folder.mkdir(parents=True)
    (folder / "A1.png").write_bytes(_png_bytes((220, 10, 10)))

    jm = JobManager(work_root=tmp_path / "work")
    sess = jm.register_asset_folder(folder)
    client = TestClient(create_app(job_manager=jm))

    r1 = client.post(f"/api/asset-folders/{sess.folder_id}/refresh")
    assert r1.status_code == 200
    rev1 = r1.json()["revision"]
    assert len(rev1) == 12

    prev = client.get(f"/api/asset-folders/{sess.folder_id}/preview/A1")
    assert prev.status_code == 200
    assert "no-cache" in prev.headers.get("cache-control", "").lower()

    (folder / "A1.png").write_bytes(_png_bytes((10, 220, 10)))
    r2 = client.post(f"/api/asset-folders/{sess.folder_id}/refresh")
    assert r2.status_code == 200
    assert r2.json()["revision"] != rev1

    # Expired folder_id returns structured error_code
    fake_video = tmp_path / "v.mp4"
    fake_video.write_bytes(b"video")
    expired = client.post(
        "/api/jobs",
        data={"asset_folder_id": "deadbeef1234", "srt_text": "[00:00.10]A1\n"},
        files=[("video", ("v.mp4", fake_video.read_bytes(), "video/mp4"))],
    )
    assert expired.status_code == 400
    assert expired.json().get("error_code") == "asset_folder_expired"
    assert expired.headers.get("x-error-code") == "asset_folder_expired"
    jm.shutdown()


def test_b3_03_nan_scale_400_expired_session_code_and_controlled_shutdown(tmp_path: Path) -> None:
    """B3-03: NaN/Inf returns 400; expired video_id returns structured error_code; shutdown gated by callback."""
    jm = JobManager(work_root=tmp_path / "work")

    client_default = TestClient(create_app(job_manager=jm))
    assert client_default.get("/api/health").json()["can_shutdown"] is False
    assert client_default.post("/api/shutdown").status_code == 403

    for bad_val in ("nan", "inf", "-inf"):
        resp = client_default.post(
            "/api/jobs",
            data={"scale_mode": "ratio", "scale_ratio": bad_val, "srt_text": "[00:00.10]A1\n"},
        )
        assert resp.status_code == 400
        assert "有限数字" in resp.json()["detail"]

    expired = client_default.post(
        "/api/jobs",
        data={"video_id": "deadbeef1234", "srt_text": "[00:00.10]A1\n", "scale_mode": "ratio", "scale_ratio": "1.0"},
    )
    assert expired.status_code == 400
    assert expired.json().get("error_code") == "video_session_expired"
    assert expired.headers.get("x-error-code") == "video_session_expired"

    flag = {"enabled": False}
    triggered = threading.Event()
    client_toggle = TestClient(
        create_app(
            job_manager=jm,
            shutdown_callback=triggered.set,
            can_shutdown=lambda: flag["enabled"],
        )
    )
    assert client_toggle.get("/api/health").json()["can_shutdown"] is False
    assert client_toggle.post("/api/shutdown").status_code == 403

    flag["enabled"] = True
    assert client_toggle.get("/api/health").json()["can_shutdown"] is True
    sd = client_toggle.post("/api/shutdown")
    assert sd.status_code == 200
    assert sd.json() == {"shutting_down": True}
    assert triggered.wait(timeout=2.0)

    jm.shutdown()
