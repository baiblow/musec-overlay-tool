"""Unit and end-to-end tests for Spec 011: non-destructive single-video editing & audio waveform."""

from __future__ import annotations

import io
import json
from pathlib import Path
import subprocess
import time

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image
import pytest

import app.jobs as jobs_module
from app.assets import AssetCatalog, DirectoryAssetSource, prepare_asset_cache
from app.jobs import JobManager
from app.main import create_app
from app.models import LayoutConfig, VideoClipSegment, VideoEditPlan
from app.pitch_detector import midi_to_hz
from app.renderer import extract_audio_waveform, probe_video, render_overlay_video
from app.runtime import get_web_dir, resolve_ffmpeg
from tests.test_mvp import _make_solid_video
from tests.test_pitch_detector import _mux_audio_into_mp4, _write_harmonic_wav


def _sample_frame_rgb(video_path: Path, timestamp_sec: float, x: int, y: int) -> tuple[int, int, int]:
    """Decode one frame at timestamp_sec via FFmpeg and sample pixel (x, y)."""
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None
    out = subprocess.check_output(
        [
            str(ffmpeg),
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{timestamp_sec:.3f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "pipe:1",
        ]
    )
    img = Image.open(io.BytesIO(out)).convert("RGB")
    r, g, b = img.getpixel((x, y))
    return int(r), int(g), int(b)


def _measure_audio_rms(video_path: Path, *, start_sec: float = 0.0, dur_sec: float = 1.0) -> float:
    """Decode mono f32le PCM slice and compute RMS amplitude."""
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None
    raw = subprocess.check_output(
        [
            str(ffmpeg),
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{start_sec:.3f}",
            "-t",
            f"{dur_sec:.3f}",
            "-i",
            str(video_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "pipe:1",
        ]
    )
    arr = np.frombuffer(raw, dtype="<f4")
    if arr.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(arr, dtype=np.float64))))


def _make_colored_png_bytes(color: tuple[int, int, int, int], size: tuple[int, int] = (48, 48)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGBA", size, color).save(buf, format="PNG")
    return buf.getvalue()


def _wait_job(client: TestClient, job_id: str, timeout: float = 40.0) -> dict:
    deadline = time.monotonic() + timeout
    last: dict = {}
    while time.monotonic() < deadline:
        resp = client.get(f"/api/jobs/{job_id}")
        assert resp.status_code == 200
        last = resp.json()
        if last["status"] in ("completed", "failed"):
            return last
        time.sleep(0.1)
    raise AssertionError(f"Job {job_id} timed out: {last}")


def _wait_pitch_task(client: TestClient, task_id: str, timeout: float = 30.0) -> dict:
    deadline = time.monotonic() + timeout
    last: dict = {}
    while time.monotonic() < deadline:
        resp = client.get(f"/api/pitch-tasks/{task_id}")
        assert resp.status_code == 200
        last = resp.json()
        if last["status"] in ("completed", "failed", "cancelled"):
            return last
        time.sleep(0.08)
    raise AssertionError(f"Pitch task {task_id} timed out: {last}")


# ---------------------------------------------------------------------------
# Model Validation & Boundary Tests
# ---------------------------------------------------------------------------


def test_video_edit_plan_validation_and_clamp() -> None:
    """VideoEditPlan enforces clip count, monotonicity, min length, volume/fade bounds, and clamping."""
    # Empty clips
    with pytest.raises(ValueError):
        VideoEditPlan(clips=()).validate(3000)

    # Too many clips (>50)
    many = tuple(VideoClipSegment(f"c{i}", i * 300, i * 300 + 250) for i in range(51))
    with pytest.raises(ValueError):
        VideoEditPlan(clips=many).validate(20000)

    # Overlapping / non-ascending clips
    with pytest.raises(ValueError):
        VideoEditPlan(
            clips=(VideoClipSegment("c1", 0, 1000), VideoClipSegment("c2", 900, 1500))
        ).validate(3000)

    # Clip shorter than 200ms
    with pytest.raises(ValueError):
        VideoEditPlan(clips=(VideoClipSegment("c1", 0, 150),)).validate(3000)

    # Clip exceeding source duration beyond rounding tolerance
    with pytest.raises(ValueError):
        VideoEditPlan(clips=(VideoClipSegment("c1", 0, 3200),)).validate(3000)

    # Volume bounds & NaN/Inf
    for bad_vol in (-0.1, 2.01, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            VideoEditPlan(
                clips=(VideoClipSegment("c1", 0, 1000),),
                audio_volume=bad_vol,
            ).validate(2000)

    # Fade & seam declick bounds
    with pytest.raises(ValueError):
        VideoEditPlan(clips=(VideoClipSegment("c1", 0, 1000),), fade_in_ms=3001).validate(2000)
    with pytest.raises(ValueError):
        VideoEditPlan(clips=(VideoClipSegment("c1", 0, 1000),), fade_out_ms=-1).validate(2000)
    with pytest.raises(ValueError):
        VideoEditPlan(clips=(VideoClipSegment("c1", 0, 1000),), seam_declick_ms=51).validate(2000)

    # Clamping tiny rounding overshoot & has_effective_edits checks
    untouched = VideoEditPlan(clips=(VideoClipSegment("c1", 0, 3000),))
    assert untouched.has_effective_edits(3000) is False
    assert untouched.output_duration_ms == 3000

    clamped = VideoEditPlan(clips=(VideoClipSegment("c1", 0, 3025),)).clamp_to_duration(3000)
    assert clamped.clips[0].source_end_ms == 3000
    assert clamped.has_effective_edits(3000) is False

    vol_changed = VideoEditPlan(clips=(VideoClipSegment("c1", 0, 3000),), audio_volume=1.5)
    assert vol_changed.has_effective_edits(3000) is True
    muted = VideoEditPlan(clips=(VideoClipSegment("c1", 0, 3000),), audio_muted=True)
    assert muted.has_effective_edits(3000) is True
    faded = VideoEditPlan(clips=(VideoClipSegment("c1", 0, 3000),), fade_in_ms=200)
    assert faded.has_effective_edits(3000) is True


# ---------------------------------------------------------------------------
# AC-2: Single-clip trim, multi-clip split+delete, audio FX, short audio,
#       no-audio, VFR, PTS offset, and pure-edit zero-sticker export
# ---------------------------------------------------------------------------


def test_ac2_single_clip_trim_and_pure_edit_api_no_stickers(tmp_path: Path) -> None:
    """AC-2: Pure-edit zero-sticker single-clip trim succeeds via POST /api/jobs and preserves yuv420p+faststart."""
    wav = _write_harmonic_wav(tmp_path / "tone.wav", [(440.0, 3.0)], amplitude=0.35)
    mp4 = _mux_audio_into_mp4(wav, tmp_path / "src.mp4", duration_sec=3.0)

    manager = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(manager))
    try:
        with mp4.open("rb") as f:
            up = client.post("/api/videos", files={"video": ("src.mp4", f, "video/mp4")})
        assert up.status_code == 200
        video_id = up.json()["video_id"]

        # Without edit_plan AND without srt_text, API still rejects with 400
        bad = client.post("/api/jobs", data={"video_id": video_id, "srt_text": ""})
        assert bad.status_code == 400

        # Pure-edit single-clip trim [500, 2300] (1800ms) without any timeline or stickers
        edit_plan = {
            "clips": [{"clip_id": "c1", "source_start_ms": 500, "source_end_ms": 2300}],
            "audio_volume": 1.0,
            "audio_muted": False,
            "fade_in_ms": 0,
            "fade_out_ms": 0,
        }
        resp = client.post(
            "/api/jobs",
            data={
                "video_id": video_id,
                "srt_text": "",
                "edit_plan": json.dumps(edit_plan),
            },
        )
        assert resp.status_code == 202, resp.text
        job = _wait_job(client, resp.json()["job_id"])
        assert job["status"] == "completed", job

        dl = client.get(job["output_url"])
        assert dl.status_code == 200
        out_mp4 = tmp_path / "pure_trim.mp4"
        out_mp4.write_bytes(dl.content)

        # Verify +faststart (moov atom appears before mdat)
        raw_bytes = dl.content
        moov_idx = raw_bytes.find(b"moov")
        mdat_idx = raw_bytes.find(b"mdat")
        assert moov_idx != -1 and mdat_idx != -1 and moov_idx < mdat_idx

        out_info = probe_video(out_mp4)
        assert out_info.has_audio is True
        assert abs(out_info.duration_ms - 1800) < 100, out_info
    finally:
        manager.shutdown()


def test_ac2_multi_clip_volume_boost_mute_and_clamped_fades(tmp_path: Path) -> None:
    """AC-2: Multi-clip split+delete supports 150% volume gain, mute (-an), and clamped fades on short clips."""
    wav = _write_harmonic_wav(tmp_path / "steady.wav", [(440.0, 3.0)], amplitude=0.25)
    mp4 = _mux_audio_into_mp4(wav, tmp_path / "src.mp4", duration_sec=3.0)
    info = probe_video(mp4)
    empty_cache = prepare_asset_cache(AssetCatalog.from_source(DirectoryAssetSource(tmp_path)), [], LayoutConfig())

    # 1. Baseline 100% multi-clip render [(0, 900), (1800, 2800)] = 1900ms
    plan_base = VideoEditPlan(
        clips=(
            VideoClipSegment("c1", 0, 900),
            VideoClipSegment("c2", 1800, 2800),
        ),
        audio_volume=1.0,
    )
    out_base = tmp_path / "out_base.mp4"
    render_overlay_video(mp4, [], empty_cache, LayoutConfig(), out_base, video_info=info, edit_plan=plan_base)
    info_base = probe_video(out_base)
    assert info_base.has_audio is True
    assert abs(info_base.duration_ms - 1900) < 100

    # 2. Boosted 150% volume + fades
    plan_boost = VideoEditPlan(
        clips=(
            VideoClipSegment("c1", 0, 900),
            VideoClipSegment("c2", 1800, 2800),
        ),
        audio_volume=1.5,
        fade_in_ms=200,
        fade_out_ms=200,
    )
    out_boost = tmp_path / "out_boost.mp4"
    render_overlay_video(mp4, [], empty_cache, LayoutConfig(), out_boost, video_info=info, edit_plan=plan_boost)
    info_boost = probe_video(out_boost)
    assert abs(info_boost.duration_ms - 1900) < 100

    # Middle window [0.4..0.8s] is outside fade-in/out and should reflect ~1.5x RMS boost
    rms_base = _measure_audio_rms(out_base, start_sec=0.4, dur_sec=0.4)
    rms_boost = _measure_audio_rms(out_boost, start_sec=0.4, dur_sec=0.4)
    assert rms_base > 0.05
    ratio = rms_boost / rms_base
    assert 1.35 <= ratio <= 1.65, f"Expected ~1.5x RMS boost, got {ratio:.3f}"

    # 3. Muted output drops audio stream cleanly
    plan_mute = VideoEditPlan(
        clips=(VideoClipSegment("c1", 0, 900), VideoClipSegment("c2", 1800, 2800)),
        audio_muted=True,
    )
    out_mute = tmp_path / "out_mute.mp4"
    render_overlay_video(mp4, [], empty_cache, LayoutConfig(), out_mute, video_info=info, edit_plan=plan_mute)
    info_mute = probe_video(out_mute)
    assert info_mute.has_audio is False
    assert abs(info_mute.duration_ms - 1900) < 100

    # 4. Extreme fade_in + fade_out > clip duration (3000+3000 on 1000ms clip) clamps without error
    plan_clamp_fade = VideoEditPlan(
        clips=(VideoClipSegment("c1", 500, 1500),),
        fade_in_ms=3000,
        fade_out_ms=3000,
    )
    out_fade = tmp_path / "out_fade.mp4"
    render_overlay_video(mp4, [], empty_cache, LayoutConfig(), out_fade, video_info=info, edit_plan=plan_clamp_fade)
    info_fade = probe_video(out_fade)
    assert abs(info_fade.duration_ms - 1000) < 100


def test_ac2_short_audio_no_audio_vfr_and_pts_offset_edits(tmp_path: Path) -> None:
    """AC-2: Edge media (short audio track, silent video, VFR, PTS-offset) render cleanly within <100ms."""
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None
    empty_cache = prepare_asset_cache(AssetCatalog.from_source(DirectoryAssetSource(tmp_path)), [], LayoutConfig())

    # 1. Short audio track: 3.0s video + only 1.0s audio; 2nd clip [1800..2800] is beyond audio end!
    short_wav = _write_harmonic_wav(tmp_path / "short.wav", [(440.0, 1.0)], amplitude=0.3)
    short_audio_mp4 = tmp_path / "short_audio.mp4"
    subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=navy:s=160x120:d=3.0:r=20",
            "-i",
            str(short_wav),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(short_audio_mp4),
        ],
        check=True,
    )
    short_info = probe_video(short_audio_mp4)
    assert short_info.duration_ms >= 2900
    assert short_info.has_audio is True
    plan_short = VideoEditPlan(
        clips=(VideoClipSegment("c1", 0, 800), VideoClipSegment("c2", 1800, 2800))
    )
    out_short = tmp_path / "out_short_audio.mp4"
    render_overlay_video(short_audio_mp4, [], empty_cache, LayoutConfig(), out_short, video_info=short_info, edit_plan=plan_short)
    out_short_info = probe_video(out_short)
    assert out_short_info.has_audio is True
    assert abs(out_short_info.duration_ms - 1800) < 100

    # 2. No-audio video multi-clip edit
    silent_mp4 = _make_solid_video(tmp_path / "silent.mp4", duration_sec=3.0, with_audio=False)
    silent_info = probe_video(silent_mp4)
    assert silent_info.has_audio is False
    plan_silent = VideoEditPlan(
        clips=(VideoClipSegment("c1", 200, 1000), VideoClipSegment("c2", 1800, 2600))
    )
    out_silent = tmp_path / "out_silent.mp4"
    render_overlay_video(silent_mp4, [], empty_cache, LayoutConfig(), out_silent, video_info=silent_info, edit_plan=plan_silent)
    out_silent_info = probe_video(out_silent)
    assert out_silent_info.has_audio is False
    assert abs(out_silent_info.duration_ms - 1600) < 100

    # 3. VFR video (concat 15fps + 30fps into MKV so avg_fps != r_fps)
    p1 = tmp_path / "vfr_15.mkv"
    p2 = tmp_path / "vfr_30.mkv"
    vfr_mkv = tmp_path / "vfr.mkv"
    subprocess.run(
        [str(ffmpeg), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=blue:s=160x120:d=1.5:r=15", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(p1)],
        check=True,
    )
    subprocess.run(
        [str(ffmpeg), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=160x120:d=1.5:r=30", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(p2)],
        check=True,
    )
    concat_list = tmp_path / "vfr_list.txt"
    concat_list.write_text(f"file '{p1.as_posix()}'\nfile '{p2.as_posix()}'\n", encoding="utf-8")
    subprocess.run(
        [str(ffmpeg), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(vfr_mkv)],
        check=True,
    )
    vfr_info = probe_video(vfr_mkv)
    plan_vfr = VideoEditPlan(
        clips=(VideoClipSegment("c1", 0, 800), VideoClipSegment("c2", 1500, 2300))
    )
    out_vfr = tmp_path / "out_vfr.mp4"
    render_overlay_video(vfr_mkv, [], empty_cache, LayoutConfig(), out_vfr, video_info=vfr_info, edit_plan=plan_vfr)
    out_vfr_info = probe_video(out_vfr)
    assert abs(out_vfr_info.duration_ms - 1600) < 100

    # 4. PTS-offset video (video starts 0.5s after audio in MKV container)
    offset_wav = _write_harmonic_wav(tmp_path / "offset.wav", [(440.0, 2.5)], amplitude=0.35)
    offset_mkv = tmp_path / "offset.mkv"
    subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-loglevel",
            "error",
            "-itsoffset",
            "0.5",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=160x120:d=2.0:r=20",
            "-i",
            str(offset_wav),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(offset_mkv),
        ],
        check=True,
    )
    offset_info = probe_video(offset_mkv)
    assert offset_info.video_start_offset_sec >= 0.4
    plan_offset = VideoEditPlan(clips=(VideoClipSegment("c1", 0, 1200),))
    out_offset = tmp_path / "out_offset.mp4"
    res_offset = render_overlay_video(offset_mkv, [], empty_cache, LayoutConfig(), out_offset, video_info=offset_info, edit_plan=plan_offset)
    out_offset_info = probe_video(out_offset)
    assert abs(out_offset_info.duration_ms - 1200) < 100
    assert any("偏移" in w for w in res_offset.warnings)


# ---------------------------------------------------------------------------
# AC-3: Waveform API (+ memory cache & silent fallback) & Edit+Pitch+Render loop
# ---------------------------------------------------------------------------


def test_ac3_waveform_api_envelope_cache_and_no_audio(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3: /api/videos/{id}/waveform extracts normalized peaks, caches in memory, and handles silent videos."""
    # 0.0..1.0s loud, 1.0..2.0s silent, 2.0..3.0s loud
    wav = _write_harmonic_wav(
        tmp_path / "wave.wav",
        [(440.0, 1.0), (None, 1.0), (523.25, 1.0)],
        amplitude=0.45,
    )
    audio_mp4 = _mux_audio_into_mp4(wav, tmp_path / "wave.mp4", duration_sec=3.0)
    silent_mp4 = _make_solid_video(tmp_path / "silent.mp4", duration_sec=2.0, with_audio=False)

    manager = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(manager))
    try:
        # Missing video returns 404
        assert client.get("/api/videos/nonexistent/waveform").status_code == 404

        with audio_mp4.open("rb") as f:
            vid_id = client.post("/api/videos", files={"video": ("wave.mp4", f, "video/mp4")}).json()["video_id"]

        r1 = client.get(f"/api/videos/{vid_id}/waveform?bins=120")
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["has_audio"] is True
        assert d1["bins"] == 120
        peaks = d1["peaks"]
        assert len(peaks) == 120
        assert all(0.0 <= p <= 1.0 for p in peaks)
        # Active thirds have high peaks; middle silent third stays near 0
        assert max(peaks[5:35]) >= 0.7
        assert max(peaks[48:72]) <= 0.1
        assert max(peaks[85:115]) >= 0.7

        # Second call hits in-memory cache without invoking extract_audio_waveform again
        def _boom(*_args, **_kwargs):
            raise AssertionError("Expected waveform cache hit, not re-extraction")

        monkeypatch.setattr(jobs_module, "extract_audio_waveform", _boom)
        r2 = client.get(f"/api/videos/{vid_id}/waveform?bins=120")
        assert r2.status_code == 200
        assert r2.json() == d1

        # Silent video safely returns has_audio=False
        monkeypatch.setattr(jobs_module, "extract_audio_waveform", extract_audio_waveform)
        with silent_mp4.open("rb") as f:
            s_id = client.post("/api/videos", files={"video": ("silent.mp4", f, "video/mp4")}).json()["video_id"]
        rs = client.get(f"/api/videos/{s_id}/waveform?bins=120")
        assert rs.status_code == 200
        ds = rs.json()
        assert ds["has_audio"] is False
        assert ds["peaks"] == []
    finally:
        manager.shutdown()


def test_ac3_end_to_end_delete_middle_pitch_detect_and_overlay_render(tmp_path: Path) -> None:
    """AC-3: Delete middle B4 -> auto pitch detect yields [A4, C#5] aligned to output_ms -> overlay matches frame."""
    # Source melody (2.4s): A4 [0.0..0.8s] -> B4 [0.8..1.6s] -> C#5 [1.6..2.4s]
    wav = _write_harmonic_wav(
        tmp_path / "abc.wav",
        [
            (midi_to_hz(69), 0.80),  # A4
            (midi_to_hz(71), 0.80),  # B4 (will be deleted!)
            (midi_to_hz(73), 0.80),  # C#5
        ],
        amplitude=0.45,
    )
    mp4 = _mux_audio_into_mp4(wav, tmp_path / "abc.mp4", duration_sec=2.4)

    manager = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(manager))
    try:
        with mp4.open("rb") as f:
            vid_id = client.post("/api/videos", files={"video": ("abc.mp4", f, "video/mp4")}).json()["video_id"]

        # Edit plan deletes B4 [800..1600], keeping A4 [0..800] and C#5 [1600..2400] -> output 1600ms.
        # Also set audio_muted=True & fade_in_ms=600 on the pitch request to prove pitch detection
        # ignores export mute/fades and still hears A4 & C#5 cleanly!
        edit_for_pitch = {
            "clips": [
                {"clip_id": "c1", "source_start_ms": 0, "source_end_ms": 800},
                {"clip_id": "c2", "source_start_ms": 1600, "source_end_ms": 2400},
            ],
            "audio_volume": 1.0,
            "audio_muted": True,
            "fade_in_ms": 600,
            "fade_out_ms": 0,
        }
        p_resp = client.post(
            f"/api/videos/{vid_id}/detect-pitch",
            json={
                "range_preset": "all",
                "accidental_mode": "sharp",
                "sensitivity": "standard",
                "edit_plan": edit_for_pitch,
            },
        )
        assert p_resp.status_code == 202, p_resp.text
        pitch_done = _wait_pitch_task(client, p_resp.json()["task_id"])
        assert pitch_done["status"] == "completed", pitch_done

        note_events = [ev for ev in pitch_done["events"] if ev["code"]]
        assert [ev["code"] for ev in note_events] == ["A4", "C#5"], note_events
        assert abs(note_events[0]["start_ms"] - 0) < 80
        assert abs(note_events[1]["start_ms"] - 800) < 80, note_events

        # Now render the edited video with the detected .lrc and distinct colored stickers:
        # A4.png = RED (240, 20, 20), C#5.png = GREEN (20, 230, 40)
        edit_for_render = {
            "clips": edit_for_pitch["clips"],
            "audio_volume": 1.0,
            "audio_muted": False,
            "fade_in_ms": 0,
            "fade_out_ms": 0,
        }
        r_resp = client.post(
            "/api/jobs",
            data={
                "video_id": vid_id,
                "srt_text": pitch_done["lrc_text"],
                "edit_plan": json.dumps(edit_for_render),
                "x": "10",
                "y": "10",
                "scale_mode": "ratio",
                "scale_ratio": "1.0",
            },
            files=[
                ("assets", ("A4.png", _make_colored_png_bytes((240, 20, 20, 255)), "image/png")),
                ("assets", ("C#5.png", _make_colored_png_bytes((20, 230, 40, 255)), "image/png")),
            ],
        )
        assert r_resp.status_code == 202, r_resp.text
        job = _wait_job(client, r_resp.json()["job_id"])
        assert job["status"] == "completed", job

        out_mp4 = tmp_path / "edited_overlay.mp4"
        out_mp4.write_bytes(client.get(job["output_url"]).content)
        out_info = probe_video(out_mp4)
        assert abs(out_info.duration_ms - 1600) < 100

        # Sample sticker region (25, 25) at t=0.4s (A4 -> red) and t=1.2s (C#5 -> green)
        r1, g1, b1 = _sample_frame_rgb(out_mp4, 0.4, 25, 25)
        assert r1 > 180 and g1 < 80 and b1 < 80, f"Expected RED for A4 at 0.4s, got {(r1, g1, b1)}"

        r2, g2, b2 = _sample_frame_rgb(out_mp4, 1.2, 25, 25)
        assert g2 > 180 and r2 < 80 and b2 < 80, f"Expected GREEN for C#5 at 1.2s, got {(r2, g2, b2)}"
    finally:
        manager.shutdown()


# ---------------------------------------------------------------------------
# AC-4: Frontend Editing Contract, Preview Guard, Undo & Desktop Close Guard
# ---------------------------------------------------------------------------


def test_ac4_frontend_edit_controls_preview_guard_and_desktop_dirty() -> None:
    """AC-4: Verify frontend edit controls, jump guard, >100% volume clamp, unified undo, and editDirty close guard."""
    import run as launcher

    web_dir = get_web_dir()
    html = (web_dir / "index.html").read_text(encoding="utf-8")
    css = (web_dir / "style.css").read_text(encoding="utf-8")
    js = (web_dir / "app.js").read_text(encoding="utf-8")

    for dom_id in (
        'id="editToolbarGroup"',
        'id="splitClipBtn"',
        'id="deleteClipBtn"',
        'id="trimInBtn"',
        'id="trimOutBtn"',
        'id="audioEditMenuBtn"',
        'id="audioEditPop"',
        'id="editAudioVolSlider"',
        'id="editAudioMuted"',
        'id="editFadeInSec"',
        'id="editFadeOutSec"',
        'id="resetEditBtn"',
    ):
        assert dom_id in html, f"Missing {dom_id} in web/index.html"

    for css_sel in (".tl-vclip", ".tl-vclip-wave", ".tl-vclip-handle", ".audio-edit-pop"):
        assert css_sel in css, f"Missing {css_sel} in web/style.css"

    # Key runtime invariants in app.js
    assert "isSeekingClipJump" in js
    assert "Math.min(1, vol)" in js or "Math.min(1," in js
    assert "remapTimelineEventsForEdit" in js
    assert "videoClips: state.videoClips.map" in js
    assert "editAudio: { ...state.editAudio }" in js
    assert "editDirty: Boolean(state.dirty.edit)" in js
    assert "/waveform?bins=" in js

    # DesktopApi close guard includes editDirty
    api = launcher.DesktopApi(job_manager=None)  # type: ignore[arg-type]
    assert api.set_dirty_state({"editDirty": True})["ok"] is True
    assert api._dirty_state["editDirty"] is True
    assert any(api._dirty_state.values()) is True
    api.set_dirty_state({"editDirty": False})
    assert any(api._dirty_state.values()) is False
