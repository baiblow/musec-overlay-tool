"""Regression tests for Spec 004 Batch 2 (B2-01 through B2-06)."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import time
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from app.assets import AssetCatalog, prepare_asset_cache
from app.jobs import JobManager
from app.models import JobRecord, LayoutConfig, TimelineEvent
from app.renderer import probe_video, render_overlay_video
from app.runtime import resolve_ffmpeg, resolve_ffprobe
from tests.test_mvp import _extract_frame_rgb, _make_solid_video


def _ffprobe_json(path: Path) -> dict:
    ffprobe = resolve_ffprobe().path
    assert ffprobe is not None
    out = subprocess.check_output(
        [str(ffprobe), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        text=True,
    )
    return json.loads(out)


def _red_sticker(path: Path, size: tuple[int, int] = (50, 50)) -> Path:
    Image.new("RGBA", size, (230, 30, 30, 255)).save(path, format="PNG")
    return path


def test_b2_01_high_fake_fps_clamped_and_marked_vfr(tmp_path: Path) -> None:
    """B2-01: WebM-style avg_frame_rate=0/0 + r_frame_rate=1000/1 must not produce 1000 fps."""
    fake_probe = json.dumps(
        {
            "streams": [
                {
                    "codec_type": "video",
                    "width": 640,
                    "height": 480,
                    "avg_frame_rate": "0/0",
                    "r_frame_rate": "1000/1",
                    "duration": "10.0",
                }
            ],
            "format": {"duration": "10.0"},
        }
    )
    dummy = tmp_path / "screen.webm"
    dummy.write_bytes(b"0")
    with patch(
        "app.renderer.subprocess.run",
        return_value=SimpleNamespace(returncode=0, stdout=fake_probe, stderr=""),
    ):
        info = probe_video(dummy)

    assert info.fps == Fraction(30, 1)
    assert info.total_frames == 300
    assert info.is_vfr is True


def test_b2_02_longer_audio_trimmed_to_video_duration_and_shorter_audio_keeps_video(tmp_path: Path) -> None:
    """B2-02: 1s video + 3s audio must produce ~1s container; 2s video + 0.5s audio must keep 2s video."""
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None

    # Case 1: 1s video + 3s audio -> output container & audio must trim to ~1s
    long_audio_mp4 = tmp_path / "v1_a3.mp4"
    subprocess.run(
        [
            str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=0x1040B0:s=160x120:r=20:d=1.0",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=3.0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(long_audio_mp4),
        ],
        check=True,
    )
    red = _red_sticker(tmp_path / "R.png")
    cache = prepare_asset_cache(AssetCatalog({"r": red}), ["R"], LayoutConfig(x=10, y=10))
    out1 = tmp_path / "out_v1_a3.mp4"
    render_overlay_video(long_audio_mp4, [TimelineEvent(1, 100, 900, "R")], cache, LayoutConfig(x=10, y=10), out1)

    p1 = _ffprobe_json(out1)
    fmt_dur1 = float(p1["format"]["duration"])
    a_dur1 = float(next(s["duration"] for s in p1["streams"] if s["codec_type"] == "audio"))
    assert abs(fmt_dur1 - 1.0) <= 0.25, f"Expected ~1s container duration, got {fmt_dur1}"
    assert abs(a_dur1 - 1.0) <= 0.25, f"Expected ~1s audio duration, got {a_dur1}"

    # Case 2: 2s video + 0.5s audio -> video must NOT be truncated to 0.5s
    short_audio_mp4 = tmp_path / "v2_a05.mp4"
    subprocess.run(
        [
            str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=0x1040B0:s=160x120:r=20:d=2.0",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=0.5",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(short_audio_mp4),
        ],
        check=True,
    )
    out2 = tmp_path / "out_v2_a05.mp4"
    render_overlay_video(short_audio_mp4, [TimelineEvent(1, 100, 1900, "R")], cache, LayoutConfig(x=10, y=10), out2)
    p2 = _ffprobe_json(out2)
    v_dur2 = float(next(s["duration"] for s in p2["streams"] if s["codec_type"] == "video"))
    assert abs(v_dur2 - 2.0) <= 0.25, f"Video should stay ~2s when audio is shorter, got {v_dur2}"


def test_b2_03_nonzero_relative_video_pts_keeps_overlay_aligned(tmp_path: Path) -> None:
    """B2-03: video starting 2s later than audio must rebase PTS so 0.5s-1.5s sticker appears at t=1.0s."""
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None

    delayed_mkv = tmp_path / "v_delayed.mkv"
    subprocess.run(
        [
            str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error",
            "-itsoffset", "2.0", "-f", "lavfi", "-i", "color=c=0x1040B0:s=160x120:r=20:d=4.0",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=6.0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(delayed_mkv),
        ],
        check=True,
    )
    info = probe_video(delayed_mkv)
    assert info.video_start_offset_sec >= 1.9
    assert abs(info.duration_ms - 4000) <= 300

    red = _red_sticker(tmp_path / "R.png")
    cache = prepare_asset_cache(AssetCatalog({"r": red}), ["R"], LayoutConfig(x=10, y=10))
    out_mp4 = tmp_path / "v_delayed_out.mp4"
    res = render_overlay_video(
        delayed_mkv,
        [TimelineEvent(1, 500, 1500, "R")],
        cache,
        LayoutConfig(x=10, y=10),
        out_mp4,
    )
    assert any("起点晚于" in w for w in res.warnings)

    f_before = _extract_frame_rgb(out_mp4, 0.2, tmp_path / "b.png").getpixel((30, 30))
    f_hit = _extract_frame_rgb(out_mp4, 1.0, tmp_path / "h.png").getpixel((30, 30))
    f_after = _extract_frame_rgb(out_mp4, 2.2, tmp_path / "a.png").getpixel((30, 30))
    assert f_before[2] > 140 and f_before[0] < 50
    assert f_hit[0] > 180 and f_hit[2] < 80, f"Expected red sticker at t=1.0s, got {f_hit}"
    assert f_after[2] > 140 and f_after[0] < 50


def test_b2_04_tail_frames_do_not_flash_off_with_eof_repeat(tmp_path: Path) -> None:
    """B2-04: when source has extra frames beyond total_frames, tail sticker must not disappear."""
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None
    src = _make_solid_video(tmp_path / "f22.mp4", width=160, height=120, fps=20, duration_sec=1.10, with_audio=False)
    vi = probe_video(src)
    vi_shy = replace(vi, total_frames=vi.total_frames - 2)

    red = _red_sticker(tmp_path / "R.png")
    cache = prepare_asset_cache(AssetCatalog({"r": red}), ["R"], LayoutConfig(x=10, y=10))
    out_mp4 = tmp_path / "tail_hold.mp4"
    render_overlay_video(src, [TimelineEvent(1, 0, None, "R")], cache, LayoutConfig(x=10, y=10), out_mp4, video_info=vi_shy)

    frames_dir = tmp_path / "frames"
    frames_dir.mkdir()
    subprocess.run(
        [str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error", "-i", str(out_mp4), str(frames_dir / "f_%03d.png")],
        check=True,
    )
    all_frames = sorted(frames_dir.glob("f_*.png"))
    assert len(all_frames) >= vi.total_frames
    for tail_frame in all_frames[-3:]:
        with Image.open(tail_frame) as im:
            px = im.convert("RGB").getpixel((30, 30))
        assert px[0] > 180 and px[2] < 80, f"Tail frame {tail_frame.name} flashed off: {px}"


def test_b2_05_and_b2_06_active_session_protected_from_expiry_and_job_snapshot_isolated(tmp_path: Path) -> None:
    """B2-05 & B2-06: expired reused VideoSession survives submit cleanup; get_job returns isolated snapshot."""
    src = _make_solid_video(tmp_path / "src.mp4", width=160, height=120, fps=10, duration_sec=0.8, with_audio=False)
    jm = JobManager(work_root=tmp_path / "work")

    # B2-06 snapshot isolation check
    rec = JobRecord(job_id="snap1", work_dir=tmp_path / "work", warnings=["w1"], missing_codes=["m1"])
    with jm._lock:
        jm._jobs["snap1"] = rec
    snap = jm.get_job("snap1")
    assert snap is not None and snap is not rec
    snap.status = "failed"
    snap.warnings.append("mutated")
    snap2 = jm.get_job("snap1")
    assert snap2 is not None and snap2.status == "queued" and snap2.warnings == ["w1"]

    # B2-05 expired session protection check
    vid, vpath = jm.allocate_video_path("src.mp4")
    vpath.write_bytes(src.read_bytes())
    sess = jm.register_video_session(vid, "src.mp4", vpath)
    with jm._lock:
        jm._videos[vid] = replace(sess, created_at=time.time() - 9000)

    fetched = jm.get_video_session(vid)
    assert fetched is not None
    jid, jdir = jm.allocate_job_dir()
    assets_dir = tmp_path / "assets"
    assets_dir.mkdir()
    jm.submit_render_job(
        job_id=jid,
        work_dir=jdir,
        video_path=fetched.path,
        srt_bytes=b"[00:00.10]A1\n",
        assets_dir=assets_dir,
        layout=LayoutConfig(),
        cleanup_video_after=False,
        cleanup_assets_after=False,
        video_id=vid,
    )
    assert vpath.is_file(), "Reused video session file must NOT be deleted by cleanup during submit!"

    deadline = time.time() + 15.0
    final_rec = None
    while time.time() < deadline:
        final_rec = jm.get_job(jid)
        if final_rec and final_rec.status in ("completed", "failed"):
            break
        time.sleep(0.05)
    assert final_rec is not None and final_rec.status == "completed", final_rec
    assert jm.get_video_session(vid) is not None
    jm.shutdown()
