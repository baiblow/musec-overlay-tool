"""Unit and integration tests for Spec 010: offline monophonic pitch-to-timeline detection."""

from __future__ import annotations

import math
from pathlib import Path
import subprocess
import threading
import time
import wave

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image
import pytest

from app.assets import is_safe_asset_code
from app.jobs import JobManager
from app.main import create_app
from app.models import PitchDetectConfig, PitchTaskRecord
from app.pitch_detector import (
    PitchDetectCancelled,
    PitchDetectError,
    detect_monophonic_pitch,
    midi_to_hz,
    parse_note_name_to_midi,
)
from app.renderer import probe_video
from app.runtime import get_web_dir, resolve_ffmpeg
from app.srt_parser import parse_srt_text
from tests.test_mvp import _make_solid_video


def _write_harmonic_wav(
    wav_path: Path,
    segments: list[tuple[float | None, float]],
    *,
    sr: int = 22050,
    amplitude: float = 0.45,
) -> Path:
    """Synthesize a clean monophonic melody with 2nd/3rd harmonics and short fade envelopes."""
    chunks: list[np.ndarray] = []
    for freq_hz, dur_sec in segments:
        n = max(1, int(round(sr * dur_sec)))
        if freq_hz is None or freq_hz <= 0:
            chunks.append(np.zeros(n, dtype=np.float64))
            continue
        t = np.arange(n, dtype=np.float64) / float(sr)
        sig = (
            1.0 * np.sin(2.0 * math.pi * freq_hz * t)
            + 0.5 * np.sin(2.0 * math.pi * 2.0 * freq_hz * t)
            + 0.25 * np.sin(2.0 * math.pi * 3.0 * freq_hz * t)
        )
        sig /= 1.75
        fade = min(n // 4, int(round(sr * 0.008)))
        if fade > 1:
            ramp = np.linspace(0.0, 1.0, fade)
            sig[:fade] *= ramp
            sig[-fade:] *= ramp[::-1]
        chunks.append(sig * amplitude)

    pcm = np.concatenate(chunks) if chunks else np.zeros(sr // 10, dtype=np.float64)
    pcm_i16 = np.clip(np.rint(pcm * 32767.0), -32768, 32767).astype("<i2")
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm_i16.tobytes())
    return wav_path


def _mux_audio_into_mp4(wav_path: Path, out_mp4: Path, *, duration_sec: float) -> Path:
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None
    subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color=c=black:s=160x120:d={duration_sec:.3f}:r=20",
            "-i",
            str(wav_path),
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
            "-b:a",
            "128k",
            "-shortest",
            str(out_mp4),
        ],
        check=True,
    )
    return out_mp4


def test_ac1_monophonic_harmonic_melody_accuracy_timing_and_clear_screen(tmp_path: Path) -> None:
    """AC-1: A4 -> B4 -> C#5 -> silence -> A5 with 2nd/3rd harmonics detects accurately within 60ms."""
    # Ground truth:
    # 0.00..0.60s A4 (440.00 Hz)
    # 0.60..1.20s B4 (493.88 Hz)
    # 1.20..1.80s C#5 (554.37 Hz)
    # 1.80..2.30s silence (500 ms -> explicit clear marker)
    # 2.30..3.00s A5 (880.00 Hz, tests first-dip fundamental protection against subharmonics!)
    wav = _write_harmonic_wav(
        tmp_path / "melody.wav",
        [
            (midi_to_hz(69), 0.60),
            (midi_to_hz(71), 0.60),
            (midi_to_hz(73), 0.60),
            (None, 0.50),
            (midi_to_hz(81), 0.70),
        ],
    )
    mp4 = _mux_audio_into_mp4(wav, tmp_path / "melody.mp4", duration_sec=3.0)
    info = probe_video(mp4)

    res = detect_monophonic_pitch(
        mp4,
        info,
        PitchDetectConfig(range_preset="all", accidental_mode="sharp", sensitivity="standard"),
    )

    note_events = [ev for ev in res.events if ev.code != ""]
    clear_events = [ev for ev in res.events if ev.code == ""]
    assert [ev.code for ev in note_events] == ["A4", "B4", "C#5", "A5"], res.events
    assert len(clear_events) >= 1, f"Expected explicit clear-screen marker for silence gap: {res.events}"

    expected_bounds = [
        ("A4", 0, 600),
        ("B4", 600, 1200),
        ("C#5", 1200, 1800),
        ("A5", 2300, 3000),
    ]
    for ev, (code, exp_start, exp_end) in zip(note_events, expected_bounds):
        assert ev.code == code
        assert abs(ev.start_ms - exp_start) < 60, f"{code} start {ev.start_ms}ms vs {exp_start}ms"
        assert ev.end_ms is not None and abs(ev.end_ms - exp_end) < 60, f"{code} end {ev.end_ms}ms vs {exp_end}ms"

    # Explicit clear marker starts near 1800ms
    mid_clear = [ev for ev in clear_events if 1700 <= ev.start_ms <= 1900]
    assert len(mid_clear) == 1, clear_events

    # LRC output round-trips cleanly through srt_parser
    parsed = parse_srt_text(res.lrc_text, default_end_ms=info.duration_ms, keep_clear_events=True)
    assert [ev.code for ev in parsed.events if ev.code] == ["A4", "B4", "C#5", "A5"]
    assert any(ev.code == "" for ev in parsed.events)
    assert res.stats["note_count"] == 4
    assert res.stats["clear_count"] >= 1
    assert res.stats["detected_min_note"] == "A4"
    assert res.stats["detected_max_note"] == "A5"


def test_ac1_pts_offset_alignment_and_repeated_note_split(tmp_path: Path) -> None:
    """TRAP-8 & Step 4: PTS-offset video aligns audio with renderer.py; split_repeated_notes splits re-articulation."""
    ffmpeg = resolve_ffmpeg().path
    assert ffmpeg is not None

    # 1. PTS-offset video: audio plays C4 (0..0.5s) then A4 (0.5..1.5s), video delayed by +0.5s PTS
    wav_off = _write_harmonic_wav(
        tmp_path / "offset.wav",
        [(midi_to_hz(60), 0.50), (midi_to_hz(69), 1.00)],
    )
    offset_mkv = tmp_path / "offset.mkv"
    subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=160x120:d=1.0:r=20",
            "-i",
            str(wav_off),
            "-filter_complex",
            "[0:v]setpts=PTS+0.5/TB[v]",
            "-map",
            "[v]",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            str(offset_mkv),
        ],
        check=True,
    )
    info_off = probe_video(offset_mkv)
    assert info_off.video_start_offset_sec >= 0.45
    res_off = detect_monophonic_pitch(
        offset_mkv,
        info_off,
        PitchDetectConfig(range_preset="all", accidental_mode="sharp"),
    )
    notes_off = [ev for ev in res_off.events if ev.code]
    assert len(notes_off) == 1 and notes_off[0].code == "A4", notes_off
    assert notes_off[0].start_ms < 80

    # 2. Repeated-note articulation split: two A4 attacks separated by a 15 dB dip inside continuous tone
    sr = 22050
    t = np.arange(int(sr * 1.2), dtype=np.float64) / sr
    env = np.ones_like(t)
    dip_center = int(sr * 0.6)
    dip_half = int(sr * 0.03)
    env[dip_center - dip_half : dip_center + dip_half] = 0.08  # > 20 dB valley
    sig = env * (np.sin(2.0 * math.pi * 440.0 * t) + 0.4 * np.sin(2.0 * math.pi * 880.0 * t)) * 0.4
    wav_rep = tmp_path / "rep.wav"
    with wave.open(str(wav_rep), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(np.clip(np.rint(sig * 32767.0), -32768, 32767).astype("<i2").tobytes())
    mp4_rep = _mux_audio_into_mp4(wav_rep, tmp_path / "rep.mp4", duration_sec=1.2)
    info_rep = probe_video(mp4_rep)

    res_no_split = detect_monophonic_pitch(
        mp4_rep,
        info_rep,
        PitchDetectConfig(range_preset="all", split_repeated_notes=False),
    )
    res_split = detect_monophonic_pitch(
        mp4_rep,
        info_rep,
        PitchDetectConfig(range_preset="all", split_repeated_notes=True),
    )
    assert [ev.code for ev in res_no_split.events if ev.code] == ["A4"]
    assert [ev.code for ev in res_split.events if ev.code] == ["A4", "A4"]


def test_ac2_enharmonic_asset_alignment_and_sharp_symbol_full_chain(tmp_path: Path) -> None:
    """AC-2: auto accidental_mode aligns Db5 & preserves casing; C#5 works through assets, srt_parser, and preview URL."""
    wav = _write_harmonic_wav(
        tmp_path / "melody2.wav",
        [
            (midi_to_hz(69), 0.50),
            (midi_to_hz(71), 0.50),
            (midi_to_hz(73), 0.50),
            (midi_to_hz(81), 0.50),
        ],
    )
    mp4 = _mux_audio_into_mp4(wav, tmp_path / "melody2.mp4", duration_sec=2.0)
    info = probe_video(mp4)

    res_auto = detect_monophonic_pitch(
        mp4,
        info,
        PitchDetectConfig(
            range_preset="assets",
            accidental_mode="auto",
            known_codes=("a4", "b4", "Db5", "a5"),
        ),
    )
    notes_auto = [ev.code for ev in res_auto.events if ev.code]
    assert notes_auto == ["a4", "b4", "Db5", "a5"]
    assert res_auto.stats["matched_ratio"] == 1.0
    assert res_auto.stats["unmatched_codes"] == []

    # Flat & natural modes + assets fallback warning when < 2 note names
    res_flat = detect_monophonic_pitch(
        mp4,
        info,
        PitchDetectConfig(range_preset="assets", accidental_mode="flat", known_codes=("ONLY_ONE",)),
    )
    assert [ev.code for ev in res_flat.events if ev.code] == ["A4", "B4", "Db5", "A5"]
    assert any("全音域" in w for w in res_flat.warnings)

    res_nat = detect_monophonic_pitch(
        mp4,
        info,
        PitchDetectConfig(range_preset="all", accidental_mode="natural"),
    )
    assert all("#" not in ev.code and "b" not in ev.code for ev in res_nat.events if ev.code)

    # Full-chain regression for `#` in asset code: is_safe_asset_code + srt_parser + preview endpoint
    assert is_safe_asset_code("C#5") is True
    assert parse_note_name_to_midi("C#5") == 73
    assert parse_note_name_to_midi("Db5") == 73
    parsed_sharp = parse_srt_text("[00:01.20]C#5\n", default_end_ms=2000)
    assert len(parsed_sharp.events) == 1 and parsed_sharp.events[0].code == "C#5"

    folder = tmp_path / "sharp_assets"
    folder.mkdir()
    Image.new("RGBA", (32, 32), (20, 140, 250, 255)).save(folder / "C#5.png", format="PNG")
    jm = JobManager(work_root=tmp_path / "work")
    sess = jm.register_asset_folder(folder)
    jm.scan_asset_folder(sess.folder_id)
    client = TestClient(create_app(job_manager=jm))
    resp = client.get(f"/api/asset-folders/{sess.folder_id}/preview/C%235")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/png")
    jm.shutdown()


def test_ac3_edge_cases_validation_http_lifecycle_cancel_and_cleanup_protection(tmp_path: Path) -> None:
    """AC-3: no-audio 400, pure silence 0 notes, invalid config validation, cancel kills FFmpeg, active video protected."""
    # 1. Config validation rejects NaN/Inf/out-of-range/invalid enum
    for bad_cfg in (
        PitchDetectConfig(ref_a4_hz=float("nan")),
        PitchDetectConfig(ref_a4_hz=float("inf")),
        PitchDetectConfig(ref_a4_hz=300.0),
        PitchDetectConfig(min_note_ms=5),
        PitchDetectConfig(min_silence_ms=10),
        PitchDetectConfig(f_min_hz=500.0, f_max_hz=400.0),
        PitchDetectConfig(range_preset="invalid"),  # type: ignore[arg-type]
        PitchDetectConfig(accidental_mode="invalid"),  # type: ignore[arg-type]
        PitchDetectConfig(sensitivity="invalid"),  # type: ignore[arg-type]
    ):
        with pytest.raises(ValueError):
            bad_cfg.validate()

    jm = JobManager(work_root=tmp_path / "work")
    client = TestClient(create_app(job_manager=jm))

    # 2. Missing video_id -> 404
    r_missing = client.post("/api/videos/no_such_id/detect-pitch", json={})
    assert r_missing.status_code == 404
    assert r_missing.json()["error_code"] == "video_session_expired"

    # 3. No-audio video -> 400 with clear Chinese message
    no_audio_mp4 = _make_solid_video(
        tmp_path / "silent_no_track.mp4",
        width=160,
        height=120,
        fps=10,
        duration_sec=0.8,
        with_audio=False,
    )
    sess_no_audio = jm.register_external_video(no_audio_mp4)
    r_no_audio = client.post(f"/api/videos/{sess_no_audio.video_id}/detect-pitch", json={})
    assert r_no_audio.status_code == 400
    assert "没有音轨" in r_no_audio.json()["detail"]

    # 4. Pure silence audio track -> completes cleanly with 0 notes and no NaN
    wav_sil = _write_harmonic_wav(tmp_path / "silence.wav", [(None, 1.0)])
    mp4_sil = _mux_audio_into_mp4(wav_sil, tmp_path / "silence.mp4", duration_sec=1.0)
    sess_sil = jm.register_external_video(mp4_sil)
    r_sil = client.post(f"/api/videos/{sess_sil.video_id}/detect-pitch", json={"range_preset": "all"})
    assert r_sil.status_code == 202
    tid = r_sil.json()["task_id"]
    deadline = time.time() + 15.0
    st = None
    while time.time() < deadline:
        st = client.get(f"/api/pitch-tasks/{tid}").json()
        if st["status"] in ("completed", "failed", "cancelled"):
            break
        time.sleep(0.05)
    assert st is not None and st["status"] == "completed", st
    assert st["events"] == []
    assert st["stats"]["note_count"] == 0
    assert len(st["warnings"]) >= 1

    # 5. Pre-cancelled event stops detect_monophonic_pitch cleanly without leftover FFmpeg
    cancel_ev = threading.Event()
    cancel_ev.set()
    with pytest.raises(PitchDetectCancelled):
        detect_monophonic_pitch(mp4_sil, sess_sil.info, PitchDetectConfig(), cancel_event=cancel_ev)

    # 6. HTTP cancel endpoint cancels an active task cleanly
    r_cancel_404 = client.post("/api/pitch-tasks/not_found/cancel")
    assert r_cancel_404.status_code == 404

    wav_long = _write_harmonic_wav(tmp_path / "long_tone.wav", [(midi_to_hz(69), 6.0)])
    mp4_long = _mux_audio_into_mp4(wav_long, tmp_path / "long_tone.mp4", duration_sec=6.0)
    sess_long = jm.register_external_video(mp4_long)
    r_sub = client.post(f"/api/videos/{sess_long.video_id}/detect-pitch", json={"range_preset": "all"})
    assert r_sub.status_code == 202
    tid2 = r_sub.json()["task_id"]
    r_can = client.post(f"/api/pitch-tasks/{tid2}/cancel")
    assert r_can.status_code == 200
    assert r_can.json()["cancelled"] is True
    deadline = time.time() + 10.0
    st2 = None
    while time.time() < deadline:
        st2 = client.get(f"/api/pitch-tasks/{tid2}").json()
        if st2["status"] in ("completed", "failed", "cancelled"):
            break
        time.sleep(0.05)
    assert st2 is not None and st2["status"] in ("cancelled", "completed")

    # 7. TRAP-6: cleanup_expired_jobs MUST NOT delete a cached video referenced by an active pitch task
    vid_id, vid_path = jm.allocate_video_path("protected.mp4")
    vid_path.write_bytes(mp4_sil.read_bytes())
    cached_sess = jm.register_video_session(vid_id, "protected.mp4", vid_path)
    with jm._lock:
        from dataclasses import replace

        # Age video session by 30 days so it would normally be swept
        jm._videos[vid_id] = replace(cached_sess, created_at=time.time() - 30 * 86400)
        jm._pitch_tasks["active_pitch_1"] = PitchTaskRecord(
            task_id="active_pitch_1",
            video_id=vid_id,
            status="running",
            created_at=time.time(),
            updated_at=time.time(),
        )
    jm.cleanup_expired_jobs(max_age_seconds=1)
    assert vid_path.is_file(), "Active pitch task video was mistakenly deleted by cleanup_expired_jobs!"
    assert jm.get_video_session(vid_id) is not None
    with jm._lock:
        jm._pitch_tasks["active_pitch_1"].status = "completed"
    jm.shutdown()


def test_ac5_frontend_auto_pitch_contracts() -> None:
    """AC-5: verify 3-mode switcher layout, Space playback guard, undo/clear-save-target, and menu wiring."""
    web_dir = get_web_dir()
    html = (web_dir / "index.html").read_text(encoding="utf-8")
    css = (web_dir / "style.css").read_text(encoding="utf-8")
    js = (web_dir / "app.js").read_text(encoding="utf-8")

    assert 'data-mode="auto"' in html
    assert 'data-cmd="auto-pitch"' in html
    assert 'id="autoPitchPanel"' in html
    assert "seg-tabs-full" in html and ".seg-tabs-full" in css
    assert 'state.timelineMode !== "tap"' in js
    assert "/detect-pitch" in js
    assert "/api/pitch-tasks/" in js
    assert "applyPitchDetectionResult" in js
    assert "ensureVideoSessionReadyForPitch" in js
    # Ensure auto-pitch result pushes undo snapshot & clears remembered Ctrl+S target
    apply_block = js.split("function applyPitchDetectionResult", 1)[1].split("async function pollPitchTask", 1)[0]
    assert "pushTimelineUndoSnapshot()" in apply_block
    assert "clearSavedTimelineTarget()" in apply_block
    assert 'state.preferredSaveFormat = "lrc"' in apply_block
