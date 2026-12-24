"""Tests for Spec 003: dual-timestamp (.srt) and single-timestamp (.lrc/.txt) compatibility."""

from __future__ import annotations

from pathlib import Path
import time

from fastapi.testclient import TestClient

from app.jobs import JobManager
from app.main import create_app
from app.srt_parser import parse_srt_bytes, parse_srt_text
from tests.test_mvp import (
    _extract_frame_rgb,
    _make_half_transparent_png,
    _make_solid_video,
    _make_two_frame_gif,
)


def test_lrc_single_timestamps_clear_screen_multitag_and_metadata() -> None:
    """AC-1 & AC-2: seamless single-ts chaining, empty clear screen, multi-tag LRC, metadata ignore."""
    lrc = (
        "[ti:演示曲目]\n"
        "[ar:通用测试]\n"
        "[offset:0]\n"
        "[00:00.50]A1\n"
        "[00:01.25]  \n"
        "[00:02.00][00:04.50]B2\n"
        "[00:03.20]PULSE\n"
    )
    res = parse_srt_text(lrc, default_end_ms=6000)
    assert res.warnings == [], f"Unexpected warnings: {res.warnings}"
    assert [(e.start_ms, e.end_ms, e.code) for e in res.events] == [
        (500, 1250, "A1"),
        (2000, 3200, "B2"),
        (3200, 4500, "PULSE"),
        (4500, 6000, "B2"),
    ]


def test_plain_single_timestamps_mixed_dual_and_numeric_srt_codes() -> None:
    """AC-3: plain single-ts lines, SRT single-ts blocks, mixed dual+single, and pure-digit codes."""
    mixed = (
        "1\n"
        "00:00:00,500 --> 00:00:01,500\n"
        "1\n\n"
        "00:02.000 alpha\n"
        "00:03.0\n"
        "00:03.50 beta\n\n"
        "2\n"
        "00:00:04,200\n"
        "gamma\n"
    )
    res = parse_srt_text(mixed, default_end_ms=5500)
    assert res.warnings == [], f"Unexpected warnings: {res.warnings}"
    assert [(e.start_ms, e.end_ms, e.code) for e in res.events] == [
        (500, 1500, "1"),
        (2000, 3000, "alpha"),
        (3500, 4200, "beta"),
        (4200, 5500, "gamma"),
    ]


def test_dual_overridden_by_empty_clear_and_duplicate_single_ts() -> None:
    """Edge cases: manual clear-screen truncates overlapping dual range; duplicate start_ms resolves."""
    text = (
        "1\n"
        "00:00:01,000 --> 00:00:04,000\n"
        "wide\n\n"
        "[00:02.00]\n"
        "[00:03.00]first\n"
        "[00:03.00]second\n"
    )
    res = parse_srt_text(text, default_end_ms=5000)
    assert [(e.start_ms, e.end_ms, e.code) for e in res.events] == [
        (1000, 2000, "wide"),
        (3000, 5000, "second"),
    ]
    assert any("重复的单时间戳" in w for w in res.warnings)


def test_lrc_trailing_beyond_video_and_open_ended_without_duration() -> None:
    """Trailing single-ts past video duration is skipped cleanly; without duration stays None."""
    lrc = "[00:01.00]A1\n[00:09.00]LATE\n"
    bounded = parse_srt_text(lrc, default_end_ms=5000)
    assert [(e.start_ms, e.end_ms, e.code) for e in bounded.events] == [(1000, 5000, "A1")]
    assert any("超出视频总时长" in w for w in bounded.warnings)

    unbounded = parse_srt_bytes("[00:01.00]A1\n[00:02.50]B2\n".encode("utf-8"))
    assert [(e.start_ms, e.end_ms, e.code) for e in unbounded.events] == [
        (1000, 2500, "A1"),
        (2500, None, "B2"),
    ]


def test_end_to_end_lrc_single_timestamp_seamless_clear_and_tail_extend(tmp_path: Path) -> None:
    """AC-4: real video + .lrc single timestamps -> pixel-verify switch, clear-screen, GIF reset, tail."""
    src_video = _make_solid_video(tmp_path / "src.mp4", width=320, height=240, fps=20, duration_sec=4.0, with_audio=True)
    png_path = _make_half_transparent_png(tmp_path / "wide.png", width=120, height=60)
    gif_path = _make_two_frame_gif(tmp_path / "tall.gif", width=60, height=120, frame_ms=200)

    # Seamless switch: wide (0.4 -> 1.1), GIF (1.1 -> 1.9), empty clear (1.9 -> 2.6),
    # GIF reset (2.6 -> 3.2), trailing PNG extends to video end (3.2 -> 4.0)
    lrc_bytes = (
        "[ti:单时间戳端到端测试]\n"
        "[00:00.40]wide\n"
        "[00:01.10]tall\n"
        "[00:01.90]\n"
        "[00:02.60]tall\n"
        "[00:03.20]wide\n"
    ).encode("utf-8")

    manager = JobManager(work_root=tmp_path / "jobs")
    client = TestClient(create_app(job_manager=manager))

    with src_video.open("rb") as fv, png_path.open("rb") as fpng, gif_path.open("rb") as fgif:
        resp = client.post(
            "/api/jobs",
            data={"x": "40", "y": "50", "scale_mode": "ratio", "scale_ratio": "1.0"},
            files=[
                ("video", ("src.mp4", fv, "video/mp4")),
                ("srt", ("timeline.lrc", lrc_bytes, "text/plain")),
                ("assets", ("wide.png", fpng, "image/png")),
                ("assets", ("tall.gif", fgif, "image/gif")),
            ],
        )

    assert resp.status_code == 202, resp.text
    job_id = resp.json()["job_id"]

    deadline = time.time() + 30.0
    final_data = None
    while time.time() < deadline:
        final_data = client.get(f"/api/jobs/{job_id}").json()
        if final_data["status"] in ("completed", "failed"):
            break
        time.sleep(0.1)

    assert final_data is not None and final_data["status"] == "completed", final_data
    assert final_data["missing_codes"] == [], f"Empty clear-screen must not trigger missing_codes: {final_data}"

    out_mp4 = tmp_path / "lrc_out.mp4"
    out_mp4.write_bytes(client.get(f"/api/jobs/{job_id}/output").content)

    def is_blue_bg(rgb: tuple[int, int, int]) -> bool:
        r, g, b = rgb
        return b > 140 and r < 50 and g < 90

    # t=0.2s: before first stamp -> clean blue
    assert is_blue_bg(_extract_frame_rgb(out_mp4, 0.2, tmp_path / "l0.png").getpixel((55, 65)))

    # t=0.8s: wide.png -> opaque red left half, transparent right half
    f_wide = _extract_frame_rgb(out_mp4, 0.8, tmp_path / "l1.png")
    assert f_wide.getpixel((55, 65))[0] > 180
    assert is_blue_bg(f_wide.getpixel((135, 65)))

    # t=1.2s: seamless switch to tall.gif Frame 0 (top green)
    f_gif1 = _extract_frame_rgb(out_mp4, 1.2, tmp_path / "l2.png")
    assert f_gif1.getpixel((55, 65))[1] > 160

    # t=2.2s: empty clear-screen interval (1.9s -> 2.6s) -> clean blue!
    f_clear = _extract_frame_rgb(out_mp4, 2.2, tmp_path / "l3.png")
    assert is_blue_bg(f_clear.getpixel((55, 65)))
    assert is_blue_bg(f_clear.getpixel((55, 140)))

    # t=2.7s: GIF re-entry at 2.6s -> elapsed 100ms -> resets to Frame 0 (green)
    f_gif2 = _extract_frame_rgb(out_mp4, 2.7, tmp_path / "l4.png")
    assert f_gif2.getpixel((55, 65))[1] > 160

    # t=3.8s: last single-ts entry (3.2s wide.png) auto-extended to end of video (4.0s)
    f_tail = _extract_frame_rgb(out_mp4, 3.8, tmp_path / "l5.png")
    assert f_tail.getpixel((55, 65))[0] > 180

    manager.shutdown()
