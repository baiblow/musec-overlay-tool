"""Regression tests for Spec 004 Batch 3 (B3-01 through B3-03 HTTP API layer)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import threading

from fastapi.testclient import TestClient
from PIL import Image

from app.jobs import JobManager
from app.main import create_app
from app.packs import PackManager


def _png_bytes(rgb: tuple[int, int, int]) -> bytes:
    buf = BytesIO()
    Image.new("RGBA", (32, 32), (*rgb, 255)).save(buf, format="PNG")
    return buf.getvalue()


def test_b3_01_timeline_parse_preserve_clear_points_and_explicit_end(tmp_path: Path) -> None:
    """B3-01: default parse omits clear rows; preserve_clear_points=1 keeps clear rows & explicit_end."""
    client = TestClient(
        create_app(job_manager=JobManager(work_root=tmp_path / "w"), pack_manager=PackManager(tmp_path / "p"))
    )
    lrc = "[00:00.50]A1\n[00:01.50]\n[00:02.00]B2\n"

    # Default backward-compatible mode
    r_default = client.post("/api/timeline/parse", data={"srt_text": lrc, "default_end_ms": "5000"})
    assert r_default.status_code == 200
    assert [(e["start_ms"], e["end_ms"], e["code"]) for e in r_default.json()["events"]] == [
        (500, 1500, "A1"),
        (2000, 5000, "B2"),
    ]

    # Editable table mode preserving clear-screen points & explicit_end flag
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

    # Dual-timestamp SRT reports explicit_end=True
    srt = "1\n00:00:00,400 --> 00:00:01,600\nA1\n"
    r_srt = client.post("/api/timeline/parse", data={"srt_text": srt, "preserve_clear_points": "1"})
    assert r_srt.status_code == 200
    assert r_srt.json()["events"][0]["explicit_end"] is True


def test_b3_02_packs_revision_nocache_preview_and_corrupt_image_400(tmp_path: Path) -> None:
    """B3-02: /api/packs exposes revision, preview sends no-cache, corrupt upload returns 400."""
    pm = PackManager(tmp_path / "packs")
    jm = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(job_manager=jm, pack_manager=pm))

    # Corrupt image rejected with 400
    bad = client.post(
        "/api/packs",
        data={"pack_name": "p1"},
        files=[("files", ("A1.png", b"not-a-valid-png", "image/png"))],
    )
    assert bad.status_code == 400
    assert "A1.png" in bad.json()["detail"]

    # Valid upload -> revision present & changes upon overwrite
    r1 = client.post(
        "/api/packs",
        data={"pack_name": "p1"},
        files=[("files", ("A1.png", _png_bytes((220, 10, 10)), "image/png"))],
    )
    assert r1.status_code == 201
    rev1 = r1.json()["pack"]["revision"]
    assert len(rev1) == 16

    listed = client.get("/api/packs")
    assert listed.status_code == 200
    assert listed.json()["packs"][0]["revision"] == rev1

    prev = client.get("/api/packs/p1/preview/A1")
    assert prev.status_code == 200
    assert "no-cache" in prev.headers.get("cache-control", "").lower()

    r2 = client.post(
        "/api/packs",
        data={"pack_name": "p1"},
        files=[("files", ("A1.png", _png_bytes((10, 220, 10)), "image/png"))],
    )
    assert r2.status_code == 201
    assert r2.json()["pack"]["revision"] != rev1
    jm.shutdown()


def test_b3_03_nan_scale_400_expired_session_code_and_controlled_shutdown(tmp_path: Path) -> None:
    """B3-03: NaN/Inf returns 400; expired video_id returns structured error_code; shutdown gated by callback."""
    jm = JobManager(work_root=tmp_path / "work")
    pm = PackManager(tmp_path / "packs")

    # Default app: shutdown disabled (403)
    client_default = TestClient(create_app(job_manager=jm, pack_manager=pm))
    assert client_default.get("/api/health").json()["can_shutdown"] is False
    assert client_default.post("/api/shutdown").status_code == 403

    # NaN / Inf scale_ratio rejected cleanly at HTTP boundary
    for bad_val in ("nan", "inf", "-inf"):
        resp = client_default.post(
            "/api/jobs",
            data={"scale_mode": "ratio", "scale_ratio": bad_val, "srt_text": "[00:00.10]A1\n"},
        )
        assert resp.status_code == 400
        assert "有限数字" in resp.json()["detail"]

    # Expired video_id returns error_code + header for frontend fallback
    expired = client_default.post(
        "/api/jobs",
        data={"video_id": "deadbeef1234", "srt_text": "[00:00.10]A1\n", "scale_mode": "ratio", "scale_ratio": "1.0"},
    )
    assert expired.status_code == 400
    assert expired.json().get("error_code") == "video_session_expired"
    assert expired.headers.get("x-error-code") == "video_session_expired"

    # Controlled dynamic shutdown toggle (DEC-3)
    flag = {"enabled": False}
    triggered = threading.Event()
    client_toggle = TestClient(
        create_app(
            job_manager=jm,
            pack_manager=pm,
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
