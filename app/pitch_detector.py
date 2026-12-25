"""Offline, instrument-neutral monophonic pitch-to-timeline detector (Spec 010).

Pure Python + NumPy DSP pipeline (strictly decoupled from FastAPI/Starlette per Constitution C6):
1. Silent streaming FFmpeg decode (mono 22050 Hz f32le) aligned with renderer.py PTS offset rules,
   bandpass-filtered, draining stderr on a background thread (Constitution C4.1) with zero console
   flash on Windows (CREATE_NO_WINDOW).
2. Zero-aliasing FFT-YIN (N=2048, W=1024, hop=256, fft_size=4096) with exact prefix-sum energy and
   first-dip fundamental protection so high-register subharmonics cannot crowd out the true pitch.
3. Track-wide adaptive silence threshold + vectorized Viterbi smoothing across MIDI states and
   UNVOICED to suppress octave blips and breathy transients.
4. Debounced segmentation, explicit silence clear-screen markers, optional repeated-note onset
   splitting, enharmonic asset-library alignment (preserving original casing), and standard `.lrc`.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
import math
from pathlib import Path
import re
import subprocess
import threading
import time

import numpy as np

from app.assets import normalize_asset_code
from app.models import PitchDetectConfig, PitchDetectResult, TimelineEvent, VideoEditPlan, VideoInfo
from app.renderer import (
    _drain_stderr,
    _hidden_subprocess_kwargs,
    build_audio_clips_filter_parts,
    register_active_ffmpeg_process,
    terminate_ffmpeg_process,
    unregister_active_ffmpeg_process,
)
from app.runtime import resolve_ffmpeg

ProgressCallback = Callable[[int, str], None]

_SR = 22050
_FRAME_N = 2048
_YIN_W = 1024
_HOP = 256
_FFT_SIZE = 4096
_CHUNK_SECONDS = 10
_PIPE_READ_BYTES = 65536
_ABS_FLOOR_DB = -50.0
_SKIP_FFT_DB = -65.0
_MAX_CANDIDATES = 6

_NOTE_NAME_RE = re.compile(r"^([A-Ga-g])([#b]?)(-?\d)$")
_LETTER_SEMITONES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
_SHARP_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_FLAT_NAMES = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")
_NATURAL_PCS = frozenset({0, 2, 4, 5, 7, 9, 11})

_RANGE_PRESET_BOUNDS: dict[str, tuple[int, int, float, float, str]] = {
    "high": (60, 96, 255.0, 2150.0, "高音域 (C4–C7)"),
    "mid": (48, 84, 128.0, 1080.0, "中音域 (C3–C6)"),
    "low": (40, 72, 80.0, 540.0, "低音域 (E2–C5)"),
    "all": (40, 96, 80.0, 2150.0, "全音域 (E2–C7)"),
}

_SENSITIVITY_PRESETS: dict[str, tuple[float, int, float]] = {
    # (dynamic_drop_db, default_min_note_ms, yin_threshold)
    "standard": (28.0, 80, 0.15),
    "fast": (33.0, 50, 0.18),
    "strict": (22.0, 120, 0.12),
}


class PitchDetectError(RuntimeError):
    """Domain error raised when offline pitch detection cannot proceed."""


class PitchDetectCancelled(RuntimeError):
    """Raised internally when a pitch detection task is cancelled by the user or app shutdown."""


def parse_note_name_to_midi(code: str) -> int | None:
    """Parse strict scientific pitch notation (`C1..C8`, `#`/`b`) into MIDI note number."""
    m = _NOTE_NAME_RE.match(str(code or "").strip())
    if not m:
        return None
    letter, accidental, octave_str = m.groups()
    octave = int(octave_str)
    semitone = _LETTER_SEMITONES[letter.lower()]
    if accidental == "#":
        semitone += 1
    elif accidental == "b":
        semitone -= 1
    midi = (octave + 1) * 12 + semitone
    if 24 <= midi <= 108:
        return midi
    return None


def midi_to_hz(midi: float, ref_a4_hz: float = 440.0) -> float:
    return float(ref_a4_hz) * (2.0 ** ((float(midi) - 69.0) / 12.0))


def hz_to_midi(hz: float, ref_a4_hz: float = 440.0) -> float:
    return 69.0 + 12.0 * math.log2(max(hz, 1e-6) / float(ref_a4_hz))


def midi_to_note_name(midi: int, style: str = "sharp", *, ref_midi_float: float | None = None) -> str:
    """Convert an integer MIDI pitch to canonical sharp/flat/natural note string."""
    m = int(midi)
    if style == "natural" and (m % 12) not in _NATURAL_PCS:
        if ref_midi_float is not None:
            down = m - 1
            up = m + 1
            m = down if abs(ref_midi_float - down) <= abs(ref_midi_float - up) else up
        else:
            m = m - 1
    octave = (m // 12) - 1
    pc = m % 12
    table = _FLAT_NAMES if style == "flat" else _SHARP_NAMES
    return f"{table[pc]}{octave}"


def format_lrc_timestamp(ms: int) -> str:
    """Format milliseconds into standard `[mm:ss.xx]` LRC tag."""
    safe = max(0, int(round(ms)))
    total_cs = int(round(safe / 10.0))
    minutes = total_cs // 6000
    rem = total_cs % 6000
    seconds = rem // 100
    cs = rem % 100
    return f"[{minutes:02d}:{seconds:02d}.{cs:02d}]"


def _resolve_pitch_range(config: PitchDetectConfig) -> tuple[int, int, float, float, str, list[str]]:
    warnings: list[str] = []
    if config.f_min_hz is not None or config.f_max_hz is not None:
        base_min_m, base_max_m, base_fmin, base_fmax, _label = _RANGE_PRESET_BOUNDS["all"]
        f_min = float(config.f_min_hz) if config.f_min_hz is not None else base_fmin
        f_max = float(config.f_max_hz) if config.f_max_hz is not None else base_fmax
        m_min = max(24, int(math.floor(hz_to_midi(f_min, config.ref_a4_hz))))
        m_max = min(96, int(math.ceil(hz_to_midi(f_max, config.ref_a4_hz))))
        if m_max <= m_min:
            m_min, m_max = base_min_m, base_max_m
        return m_min, m_max, f_min, f_max, f"自定义 ({int(f_min)}–{int(f_max)} Hz)", warnings

    if config.range_preset == "assets":
        parsed_midis: list[int] = []
        for raw_code in config.known_codes:
            m = parse_note_name_to_midi(raw_code)
            if m is not None and 24 <= m <= 96:
                parsed_midis.append(m)
        unique_midis = sorted(set(parsed_midis))
        if len(unique_midis) >= 2:
            m_min = max(24, unique_midis[0] - 2)
            m_max = min(96, unique_midis[-1] + 2)
            f_min = max(32.0, midi_to_hz(m_min - 0.6, config.ref_a4_hz))
            f_max = min(2250.0, midi_to_hz(m_max + 0.6, config.ref_a4_hz))
            label = f"按素材库 ({midi_to_note_name(m_min)}–{midi_to_note_name(m_max)})"
            return m_min, m_max, f_min, f_max, label, warnings
        warnings.append("当前素材库中有效音名素材不足 2 个，已自动回退为「全音域 (E2–C7)」识别。")
        m_min, m_max, f_min, f_max, label = _RANGE_PRESET_BOUNDS["all"]
        return m_min, m_max, f_min, f_max, label, warnings

    m_min, m_max, f_min, f_max, label = _RANGE_PRESET_BOUNDS[config.range_preset]
    return m_min, m_max, f_min, f_max, label, warnings


def _build_known_code_lookup(known_codes: tuple[str, ...]) -> tuple[dict[int, str], set[str]]:
    """Map MIDI integer -> user's exact asset stem (enharmonic-aware), plus normalized known set."""
    by_midi: dict[int, str] = {}
    norm_set: set[str] = set()
    for raw in known_codes:
        cleaned = str(raw or "").strip()
        if not cleaned:
            continue
        norm_set.add(normalize_asset_code(cleaned))
        midi = parse_note_name_to_midi(cleaned)
        if midi is not None and midi not in by_midi:
            by_midi[midi] = cleaned
    return by_midi, norm_set


def _extract_yin_candidates_batch(
    frames: np.ndarray,
    *,
    tau_min: int,
    tau_max: int,
    yin_threshold: float,
    ref_a4_hz: float,
) -> tuple[np.ndarray, list[list[tuple[float, float, bool]]]]:
    """Compute exact RMS (dB) and first-dip-protected FFT-YIN candidates for a batch of frames."""
    num_frames = frames.shape[0]
    if num_frames == 0:
        return np.empty(0, dtype=np.float64), []

    x64 = frames.astype(np.float64, copy=False)
    x_ref = x64[:, :_YIN_W]
    rms = np.sqrt(np.mean(x_ref * x_ref, axis=1))
    rms_db = 20.0 * np.log10(rms + 1e-12)

    candidates_list: list[list[tuple[float, float, bool]]] = [[] for _ in range(num_frames)]
    active_indices = np.flatnonzero(rms_db >= _SKIP_FFT_DB)
    if active_indices.size == 0:
        return rms_db, candidates_list

    ax = x64[active_indices]
    ax_ref = ax[:, :_YIN_W]

    # Exact sliding energy via prefix sum: E_tau[b, t] = sum_{j=0}^{W-1} x[b, j+t]^2
    x2 = ax * ax
    cs = np.zeros((ax.shape[0], _FRAME_N + 1), dtype=np.float64)
    np.cumsum(x2, axis=1, out=cs[:, 1:])
    e0 = cs[:, _YIN_W : _YIN_W + 1]
    e_tau = cs[:, _YIN_W : 2 * _YIN_W + 1] - cs[:, 0 : _YIN_W + 1]

    # Zero-aliasing linear cross-correlation via 2*N = 4096 real FFT
    spec_ref = np.fft.rfft(ax_ref, n=_FFT_SIZE, axis=1)
    spec_full = np.fft.rfft(ax, n=_FFT_SIZE, axis=1)
    corr = np.fft.irfft(np.conj(spec_ref) * spec_full, n=_FFT_SIZE, axis=1)[:, : _YIN_W + 1]

    diff = np.maximum(e0 + e_tau - 2.0 * corr, 0.0)
    diff[:, 0] = 0.0

    running = np.cumsum(diff[:, 1:], axis=1)
    taus = np.arange(1, _YIN_W + 1, dtype=np.float64)[None, :]
    cmndf = np.ones_like(diff)
    np.divide(diff[:, 1:] * taus, running, out=cmndf[:, 1:], where=running > 1e-12)

    lo = max(2, min(tau_min, _YIN_W - 2))
    hi = max(lo + 1, min(tau_max, _YIN_W - 1))

    for row_idx, frame_idx in enumerate(active_indices):
        c = cmndf[row_idx]
        seg = c[lo : hi + 1]
        prev_v = c[lo - 1 : hi]
        next_v = c[lo + 1 : hi + 2]
        is_min = ((seg <= prev_v) & (seg < next_v)) | ((seg < prev_v) & (seg <= next_v))
        min_offsets = np.flatnonzero(is_min & (seg < 0.60))
        if min_offsets.size == 0:
            continue

        # Interpolate all qualifying local minima in ascending tau (highest frequency first).
        raw_dips: list[tuple[float, float, float]] = []  # (tau_hat, val_hat, midi_f)
        for off in min_offsets:
            m = int(lo + off)
            y0, y1, y2 = float(c[m - 1]), float(c[m]), float(c[m + 1])
            denom = y0 - 2.0 * y1 + y2
            if abs(denom) > 1e-12:
                delta = 0.5 * (y0 - y2) / denom
                delta = max(-0.5, min(0.5, delta))
                val_hat = max(0.0, min(y1, y1 - 0.25 * (y0 - y2) * delta))
            else:
                delta = 0.0
                val_hat = max(0.0, y1)
            tau_hat = m + delta
            if tau_hat <= 1.0:
                continue
            f0 = _SR / tau_hat
            midi_f = hz_to_midi(f0, ref_a4_hz)
            raw_dips.append((tau_hat, val_hat, midi_f))

        if not raw_dips:
            continue

        # 1. First-dip fundamental protection: lock the earliest dip below yin_threshold
        #    (fallback < 0.25) so high-register subharmonics (2*tau, 3*tau, 5*tau...) cannot
        #    crowd out the true fundamental.
        first_fund_idx: int | None = None
        for idx, (_tau, val, _mf) in enumerate(raw_dips):
            if val < yin_threshold:
                first_fund_idx = idx
                break
        if first_fund_idx is None:
            for idx, (_tau, val, _mf) in enumerate(raw_dips):
                if val < 0.25:
                    first_fund_idx = idx
                    break

        selected: list[tuple[float, float, bool]] = []  # (midi_f, cmndf_val, is_first_fund)

        def _try_add(midi_f: float, val_hat: float, is_first: bool) -> None:
            if len(selected) >= _MAX_CANDIDATES:
                return
            for existing_mf, _, _ in selected:
                if abs(existing_mf - midi_f) < 0.4:
                    return
            selected.append((midi_f, val_hat, is_first))

        if first_fund_idx is not None:
            _tau, val, mf = raw_dips[first_fund_idx]
            _try_add(mf, val, True)

        # 2. Include up to 2 additional early (high-frequency) dips under relaxed threshold 0.45.
        early_added = 0
        for idx, (_tau, val, mf) in enumerate(raw_dips):
            if idx == first_fund_idx or val >= 0.45:
                continue
            before_n = len(selected)
            _try_add(mf, val, False)
            if len(selected) > before_n:
                early_added += 1
                if early_added >= 2:
                    break

        # 3. Fill remaining slots by deepest (lowest cmndf) dips.
        for _tau, val, mf in sorted(raw_dips, key=lambda item: item[1]):
            if len(selected) >= _MAX_CANDIDATES:
                break
            _try_add(mf, val, False)

        candidates_list[int(frame_idx)] = selected

    return rms_db, candidates_list


def _viterbi_decode(
    rms_db: np.ndarray,
    candidates: list[list[tuple[float, float, bool]]],
    *,
    midi_min: int,
    midi_max: int,
    silence_th: float,
    yin_threshold: float,
) -> np.ndarray:
    """Vectorized Viterbi path decoding over [midi_min..midi_max] + UNVOICED state."""
    num_frames = len(rms_db)
    num_pitches = midi_max - midi_min + 1
    unvoiced_state = num_pitches
    num_states = num_pitches + 1

    if num_frames == 0:
        return np.empty(0, dtype=np.int32)

    # Precompute transition penalty matrix (num_states x num_states)
    trans_pen = np.zeros((num_states, num_states), dtype=np.float64)
    p_idx = np.arange(num_pitches)
    dist = np.abs(p_idx[:, None] - p_idx[None, :])
    step_pen = np.where(
        dist == 0,
        0.0,
        np.where(dist <= 7, 0.9 + 0.08 * dist, 1.8 + 0.04 * dist),
    )
    octave_mask = (
        (dist == 11)
        | (dist == 12)
        | (dist == 13)
        | (dist == 23)
        | (dist == 24)
        | (dist == 25)
    )
    step_pen = np.where(octave_mask, 3.4, step_pen)
    trans_pen[:num_pitches, :num_pitches] = step_pen
    trans_pen[:num_pitches, unvoiced_state] = 1.2
    trans_pen[unvoiced_state, :num_pitches] = 1.2
    trans_pen[unvoiced_state, unvoiced_state] = 0.0

    backptr = np.zeros((num_frames, num_states), dtype=np.int16)
    dp = np.full(num_states, -2.0, dtype=np.float64)
    dp[unvoiced_state] = 0.0

    cols = np.arange(num_states)
    emit = np.empty(num_states, dtype=np.float64)

    for t in range(num_frames):
        cands = candidates[t]
        if rms_db[t] < silence_th or not cands:
            emit[:num_pitches] = -3.0
            emit[unvoiced_state] = 2.5
        else:
            emit[:num_pitches] = -2.2
            best_conf = 0.0
            for mf, cmndf_val, is_first in cands:
                conf = max(0.0, 1.0 - cmndf_val)
                if conf > best_conf:
                    best_conf = conf
                if is_first and cmndf_val < yin_threshold:
                    bonus = 0.70
                elif is_first:
                    bonus = 0.25
                else:
                    bonus = 0.0
                center = int(round(mf))
                for m in (center - 1, center, center + 1):
                    if midi_min <= m <= midi_max:
                        d_semi = abs(m - mf)
                        if d_semi < 0.75:
                            prox = 1.0 - (d_semi / 0.75) ** 2
                            score = 2.8 * conf * prox + bonus * max(0.0, 1.0 - d_semi)
                            s_idx = m - midi_min
                            if score > emit[s_idx]:
                                emit[s_idx] = score
            # Weakly periodic frames (high cmndf across all candidates) lean toward UNVOICED.
            emit[unvoiced_state] = 0.35 if best_conf >= 0.65 else (1.8 - best_conf)

        if t == 0:
            dp = emit.copy()
        else:
            scores = dp[:, None] - trans_pen
            best_prev = np.argmax(scores, axis=0)
            backptr[t] = best_prev
            dp = scores[best_prev, cols] + emit

    path = np.empty(num_frames, dtype=np.int32)
    cur = int(np.argmax(dp))
    path[num_frames - 1] = cur
    for t in range(num_frames - 1, 0, -1):
        cur = int(backptr[t, cur])
        path[t - 1] = cur
    return path


def _segment_path_to_notes(
    path: np.ndarray,
    rms_db: np.ndarray,
    candidates: list[list[tuple[float, float, bool]]],
    frame_times_ms: np.ndarray,
    *,
    midi_min: int,
    unvoiced_state: int,
    duration_ms: int,
    min_note_ms: int,
    min_silence_ms: int,
    max_gap_merge_ms: int,
    split_repeated_notes: bool,
) -> list[tuple[int | None, int, int, float | None]]:
    """Run-length segment Viterbi path with gap bridging, min-note filtering, and optional onset split."""
    n = len(path)
    if n == 0:
        return []
    hop_ms = int(round(_HOP * 1000.0 / _SR))

    def _seg_bounds(sf: int, ef: int) -> tuple[int, int]:
        st = max(0, int(frame_times_ms[sf]))
        en = int(frame_times_ms[ef]) if ef < n else min(duration_ms, int(frame_times_ms[-1]) + hop_ms)
        en = max(st, min(duration_ms, en))
        return st, en

    # Initial run-length encoding: [midi_or_none, start_frame, end_frame]
    runs: list[list[int | None]] = []
    cur_state = int(path[0])
    cur_start = 0
    for i in range(1, n):
        st = int(path[i])
        if st != cur_state:
            midi_val = None if cur_state == unvoiced_state else (midi_min + cur_state)
            runs.append([midi_val, cur_start, i])
            cur_state = st
            cur_start = i
    midi_val = None if cur_state == unvoiced_state else (midi_min + cur_state)
    runs.append([midi_val, cur_start, n])

    def _merge_adjacent(items: list[list[int | None]]) -> list[list[int | None]]:
        merged: list[list[int | None]] = []
        for item in items:
            if merged and merged[-1][0] == item[0]:
                merged[-1][2] = item[2]
            else:
                merged.append([item[0], item[1], item[2]])
        return merged

    def _bridge_same_pitch_gaps(items: list[list[int | None]]) -> list[list[int | None]]:
        if max_gap_merge_ms <= 0:
            return items
        changed = True
        out = items
        while changed:
            changed = False
            nxt: list[list[int | None]] = []
            i = 0
            while i < len(out):
                if (
                    0 < i < len(out) - 1
                    and out[i][0] is None
                    and nxt
                    and nxt[-1][0] is not None
                    and nxt[-1][0] == out[i + 1][0]
                ):
                    gs, ge = _seg_bounds(int(out[i][1]), int(out[i][2]))  # type: ignore[arg-type]
                    if ge - gs < max_gap_merge_ms:
                        nxt[-1][2] = out[i + 1][2]
                        i += 2
                        changed = True
                        continue
                nxt.append(out[i])
                i += 1
            out = _merge_adjacent(nxt)
        return out

    runs = _bridge_same_pitch_gaps(_merge_adjacent(runs))

    # Drop isolated voiced blips shorter than min_note_ms -> turn into silence and re-bridge.
    cleaned: list[list[int | None]] = []
    for item in runs:
        m_val, sf, ef = item[0], int(item[1]), int(item[2])  # type: ignore[arg-type]
        if m_val is not None:
            st, en = _seg_bounds(sf, ef)
            if en - st < min_note_ms:
                cleaned.append([None, sf, ef])
                continue
        cleaned.append([m_val, sf, ef])
    runs = _bridge_same_pitch_gaps(_merge_adjacent(cleaned))

    # Optional repeated-note articulation split on >= 6 dB RMS valley + rise inside same pitch.
    if split_repeated_notes:
        min_gap_frames = max(2, int(round(min_note_ms / max(1.0, _HOP * 1000.0 / _SR))))
        look_frames = max(3, int(round(120.0 / max(1.0, _HOP * 1000.0 / _SR))))
        split_runs: list[list[int | None]] = []
        for item in runs:
            m_val, sf, ef = item[0], int(item[1]), int(item[2])  # type: ignore[arg-type]
            if m_val is None or (ef - sf) < 2 * min_gap_frames:
                split_runs.append(item)
                continue
            seg_rms = rms_db[sf:ef]
            cuts: list[int] = [sf]
            last_cut = sf
            i = sf + min_gap_frames
            while i <= ef - min_gap_frames:
                local_idx = i - sf
                pre_peak = float(np.max(seg_rms[max(0, local_idx - look_frames) : local_idx]))
                post_peak = float(np.max(seg_rms[local_idx + 1 : min(len(seg_rms), local_idx + 1 + look_frames)]))
                cur_val = float(seg_rms[local_idx])
                is_valley = cur_val <= float(seg_rms[local_idx - 1]) and cur_val <= float(seg_rms[local_idx + 1])
                if is_valley and (pre_peak - cur_val >= 6.0) and (post_peak - cur_val >= 6.0):
                    # Place re-trigger right at onset rise (1 frame after valley).
                    cut_f = min(ef - min_gap_frames, i + 1)
                    if cut_f - last_cut >= min_gap_frames:
                        cuts.append(cut_f)
                        last_cut = cut_f
                        i = cut_f + min_gap_frames
                        continue
                i += 1
            cuts.append(ef)
            for a, b in zip(cuts, cuts[1:]):
                split_runs.append([m_val, a, b])
        runs = split_runs

    # Convert to timed segments with representative median continuous midi_f per voiced note.
    timed: list[tuple[int | None, int, int, float | None]] = []
    for item in runs:
        m_val, sf, ef = item[0], int(item[1]), int(item[2])  # type: ignore[arg-type]
        st, en = _seg_bounds(sf, ef)
        if en <= st:
            continue
        ref_mf: float | None = None
        if m_val is not None:
            near_mfs: list[float] = []
            for f_i in range(sf, ef):
                for mf, _cval, _is_f in candidates[f_i]:
                    if abs(mf - m_val) <= 0.75:
                        near_mfs.append(mf)
                        break
            if near_mfs:
                ref_mf = float(np.median(near_mfs))
        timed.append((m_val, st, en, ref_mf))

    # Strip leading silence before first voiced note so we never emit a bogus 00:00.00 blank row.
    first_voiced = next((idx for idx, seg in enumerate(timed) if seg[0] is not None), None)
    if first_voiced is None:
        return []
    timed = timed[first_voiced:]

    # Keep only silences >= min_silence_ms; absorb shorter silences into preceding note.
    final_segs: list[tuple[int | None, int, int, float | None]] = []
    for seg in timed:
        m_val, st, en, ref_mf = seg
        if m_val is None:
            if en - st >= min_silence_ms:
                final_segs.append((None, st, en, None))
            elif final_segs and final_segs[-1][0] is not None:
                prev_m, prev_s, _prev_e, prev_mf = final_segs[-1]
                final_segs[-1] = (prev_m, prev_s, en, prev_mf)
        else:
            if final_segs and final_segs[-1][0] is not None and final_segs[-1][2] < st:
                prev_m, prev_s, _prev_e, prev_mf = final_segs[-1]
                final_segs[-1] = (prev_m, prev_s, st, prev_mf)
            final_segs.append((m_val, st, en, ref_mf))

    # Ensure trailing silence extends cleanly to video duration if >= min_silence_ms,
    # otherwise extend final note to video duration.
    if final_segs:
        last_m, last_s, last_e, last_mf = final_segs[-1]
        if last_m is None:
            if duration_ms - last_s >= min_silence_ms:
                final_segs[-1] = (None, last_s, duration_ms, None)
            else:
                final_segs.pop()
                if final_segs and final_segs[-1][0] is not None:
                    pm, ps, _pe, pmf = final_segs[-1]
                    final_segs[-1] = (pm, ps, duration_ms, pmf)
        else:
            tail_gap = duration_ms - last_e
            if tail_gap >= min_silence_ms:
                final_segs.append((None, last_e, duration_ms, None))
            elif duration_ms > last_e:
                final_segs[-1] = (last_m, last_s, duration_ms, last_mf)

    return final_segs


def detect_monophonic_pitch(
    video_path: Path,
    video_info: VideoInfo,
    config: PitchDetectConfig | None = None,
    *,
    on_progress: ProgressCallback | None = None,
    cancel_event: threading.Event | None = None,
    on_process_started: Callable[[subprocess.Popen | None], None] | None = None,
    edit_plan: VideoEditPlan | None = None,
    clip_segments: list[tuple[int, int]] | None = None,
) -> PitchDetectResult:
    """Detect monophonic instrument pitch timeline from video_path offline using FFmpeg + NumPy."""
    _ = clip_segments
    t0 = time.monotonic()
    cfg = config or PitchDetectConfig()
    cfg.validate()

    if not video_info.has_audio:
        raise PitchDetectError("当前源视频没有音轨，无法执行自动听音识别。")
    if not video_path.is_file():
        raise PitchDetectError("源视频文件不存在或已被移动，请重新选择视频。")

    active_plan: VideoEditPlan | None = None
    if edit_plan is not None and edit_plan.clips:
        clamped = edit_plan.clamp_to_duration(video_info.duration_ms)
        clamped.validate(video_info.duration_ms)
        if (
            len(clamped.clips) != 1
            or clamped.clips[0].source_start_ms > 0
            or clamped.clips[0].source_end_ms < max(0, video_info.duration_ms - 10)
        ):
            active_plan = clamped

    effective_duration_ms = active_plan.output_duration_ms if active_plan is not None else video_info.duration_ms
    if effective_duration_ms > cfg.max_duration_ms:
        max_min = int(round(cfg.max_duration_ms / 60000.0))
        raise PitchDetectError(f"当前视频时长超过离线自动听音上限（{max_min} 分钟），请先裁剪后再识别。")

    ffmpeg = resolve_ffmpeg()
    if not ffmpeg.available or ffmpeg.path is None:
        raise PitchDetectError("未找到 ffmpeg 可执行文件，无法解码音轨。")

    midi_min, midi_max, f_min_hz, f_max_hz, range_label, warnings = _resolve_pitch_range(cfg)
    dynamic_drop_db, default_min_note_ms, yin_threshold = _SENSITIVITY_PRESETS[cfg.sensitivity]
    min_note_ms = cfg.min_note_ms if cfg.min_note_ms is not None else default_min_note_ms

    if on_progress is not None:
        on_progress(5, "正在静默解码源视频音轨并滤除杂音…")

    hp_hz = max(45.0, f_min_hz * 0.8)
    lp_hz = min(9000.0, f_max_hz * 2.5)
    duration_sec = max(0.05, effective_duration_ms / 1000.0)

    if active_plan is not None:
        # Reuse the exact edited clip slicing (apad + atrim + concat) without export fade/mute
        # so detected .lrc timestamps match edited output_ms 1:1.
        fc_parts = build_audio_clips_filter_parts(
            "[0:a:0]",
            video_info,
            active_plan,
            apply_output_fx=False,
            output_label="a_edit",
        )
        fc_parts.append(f"[a_edit]highpass=f={hp_hz:.2f},lowpass=f={lp_hz:.2f}[a_out]")
        cmd = [
            str(ffmpeg.path),
            "-hide_banner",
            "-v",
            "error",
            "-i",
            str(video_path),
            "-filter_complex",
            ";".join(fc_parts),
            "-map",
            "[a_out]",
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(_SR),
            "-f",
            "f32le",
            "pipe:1",
        ]
    else:
        # Build audio filtergraph synchronized with renderer.py PTS offset behavior.
        filters: list[str] = []
        offset_sec = float(video_info.video_start_offset_sec or 0.0)
        offset_ms = int(round(offset_sec * 1000))
        if offset_sec > 0.005:
            if video_info.audio_duration_ms is None or video_info.audio_duration_ms > offset_ms + 50:
                filters.append(f"atrim=start={offset_sec:.6f}:end={offset_sec + duration_sec:.6f}")
                filters.append("asetpts=PTS-STARTPTS")
            else:
                filters.append(f"atrim=end={duration_sec:.6f}")
                filters.append("asetpts=PTS-STARTPTS")
        else:
            filters.append("aresample=async=1:first_pts=0")

        filters.append(f"highpass=f={hp_hz:.2f}")
        filters.append(f"lowpass=f={lp_hz:.2f}")

        cmd = [
            str(ffmpeg.path),
            "-hide_banner",
            "-v",
            "error",
            "-i",
            str(video_path),
            "-map",
            "0:a:0",
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(_SR),
            "-af",
            ",".join(filters),
            "-f",
            "f32le",
            "pipe:1",
        ]

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        **_hidden_subprocess_kwargs(),
    )
    register_active_ffmpeg_process(proc)
    if on_process_started is not None:
        on_process_started(proc)

    stderr_lines: deque[str] = deque(maxlen=40)
    stderr_thread = threading.Thread(
        target=_drain_stderr,
        args=(proc.stderr, stderr_lines),
        daemon=True,
        name="musec-pitch-stderr",
    )
    stderr_thread.start()

    tau_min = max(2, int(math.floor(_SR / max(f_max_hz, 40.0))))
    tau_max = min(_YIN_W - 1, int(math.ceil(_SR / max(f_min_hz, 25.0))))
    expected_total_samples = max(_FRAME_N, int(round(duration_sec * _SR)))
    chunk_trigger_samples = _SR * _CHUNK_SECONDS

    all_rms_parts: list[np.ndarray] = []
    all_candidates: list[list[tuple[float, float, bool]]] = []
    buf = np.empty(0, dtype=np.float32)
    remainder_bytes = b""
    total_samples_seen = 0
    last_reported_pct = 5

    def _consume_buffer(flush_all: bool = False) -> None:
        nonlocal buf
        if buf.size < _FRAME_N:
            if flush_all and buf.size >= _YIN_W:
                padded = np.zeros(_FRAME_N, dtype=np.float32)
                padded[: buf.size] = buf
                frames_view = padded[None, :]
                rms_chunk, cands_chunk = _extract_yin_candidates_batch(
                    frames_view,
                    tau_min=tau_min,
                    tau_max=tau_max,
                    yin_threshold=yin_threshold,
                    ref_a4_hz=cfg.ref_a4_hz,
                )
                all_rms_parts.append(rms_chunk)
                all_candidates.extend(cands_chunk)
                buf = np.empty(0, dtype=np.float32)
            return

        num_frames = (buf.size - _FRAME_N) // _HOP + 1
        stride = buf.strides[0]
        frames_view = np.lib.stride_tricks.as_strided(
            buf,
            shape=(num_frames, _FRAME_N),
            strides=(stride * _HOP, stride),
        )
        # Process in bounded sub-batches of 256 frames to keep peak RAM < 16 MB.
        for start in range(0, num_frames, 256):
            if cancel_event is not None and cancel_event.is_set():
                raise PitchDetectCancelled("已取消自动听音识别。")
            sub = frames_view[start : start + 256]
            rms_chunk, cands_chunk = _extract_yin_candidates_batch(
                sub,
                tau_min=tau_min,
                tau_max=tau_max,
                yin_threshold=yin_threshold,
                ref_a4_hz=cfg.ref_a4_hz,
            )
            all_rms_parts.append(rms_chunk)
            all_candidates.extend(cands_chunk)

        consumed = num_frames * _HOP
        buf = np.ascontiguousarray(buf[consumed:])

    cancelled = False
    try:
        assert proc.stdout is not None
        pending_arrays: list[np.ndarray] = []
        pending_samples = 0
        while True:
            if cancel_event is not None and cancel_event.is_set():
                cancelled = True
                terminate_ffmpeg_process(proc)
                raise PitchDetectCancelled("已取消自动听音识别。")

            raw = proc.stdout.read(_PIPE_READ_BYTES)
            if not raw:
                break
            if remainder_bytes:
                raw = remainder_bytes + raw
                remainder_bytes = b""
            rem = len(raw) % 4
            if rem:
                remainder_bytes = raw[-rem:]
                raw = raw[:-rem]
            if not raw:
                continue

            arr = np.frombuffer(raw, dtype="<f4").copy()
            pending_arrays.append(arr)
            pending_samples += arr.size
            total_samples_seen += arr.size

            if buf.size + pending_samples >= chunk_trigger_samples:
                buf = np.concatenate([buf, *pending_arrays]) if buf.size else np.concatenate(pending_arrays)
                pending_arrays.clear()
                pending_samples = 0
                _consume_buffer(flush_all=False)
                if on_progress is not None:
                    frac = min(1.0, total_samples_seen / float(expected_total_samples))
                    pct = 5 + int(frac * 73)
                    if pct >= last_reported_pct + 2:
                        last_reported_pct = pct
                        on_progress(min(78, pct), f"正在逐帧分析基频（{min(100, int(frac * 100))}%）…")

        if pending_arrays:
            buf = np.concatenate([buf, *pending_arrays]) if buf.size else np.concatenate(pending_arrays)
            pending_arrays.clear()
        _consume_buffer(flush_all=True)

        return_code = proc.wait()
        stderr_thread.join(timeout=3.0)
    except PitchDetectCancelled:
        cancelled = True
        terminate_ffmpeg_process(proc)
        stderr_thread.join(timeout=2.0)
        raise
    finally:
        try:
            if proc.stdout is not None:
                proc.stdout.close()
        except OSError:
            pass
        unregister_active_ffmpeg_process(proc)
        if on_process_started is not None:
            on_process_started(None)

    if not cancelled and return_code != 0:
        tail = "\n".join(list(stderr_lines)[-8:])
        raise PitchDetectError(f"FFmpeg 音频解码失败（退出码 {return_code}）：{tail or '无详细日志'}")

    if cancel_event is not None and cancel_event.is_set():
        raise PitchDetectCancelled("已取消自动听音识别。")

    rms_arr = np.concatenate(all_rms_parts) if all_rms_parts else np.empty(0, dtype=np.float64)
    num_frames = rms_arr.size

    if on_progress is not None:
        on_progress(80, "正在执行抗八度跳变平滑解码…")

    if num_frames == 0 or float(np.max(rms_arr)) < _ABS_FLOOR_DB:
        warnings.append("音轨整体音量过低或为纯静音，未检测到有效乐音。")
        elapsed_ms = int(round((time.monotonic() - t0) * 1000))
        if on_progress is not None:
            on_progress(100, "识别完成（未检测到有效乐音）。")
        return PitchDetectResult(
            events=[],
            lrc_text="",
            warnings=warnings,
            stats={
                "note_count": 0,
                "clear_count": 0,
                "detected_min_note": None,
                "detected_max_note": None,
                "matched_ratio": None,
                "unmatched_codes": [],
                "elapsed_ms": elapsed_ms,
                "range_used": range_label,
            },
        )

    active_rms = rms_arr[rms_arr >= _ABS_FLOOR_DB]
    p90_db = float(np.percentile(active_rms, 90)) if active_rms.size > 0 else _ABS_FLOOR_DB
    silence_th = max(_ABS_FLOOR_DB, p90_db - dynamic_drop_db)

    path = _viterbi_decode(
        rms_arr,
        all_candidates,
        midi_min=midi_min,
        midi_max=midi_max,
        silence_th=silence_th,
        yin_threshold=yin_threshold,
    )

    if cancel_event is not None and cancel_event.is_set():
        raise PitchDetectCancelled("已取消自动听音识别。")

    if on_progress is not None:
        on_progress(92, "正在整理音符分段、清屏留白并对齐素材库…")

    frame_times_ms = np.rint((np.arange(num_frames, dtype=np.float64) * _HOP + (_YIN_W / 2.0)) * 1000.0 / _SR).astype(
        np.int64
    )
    unvoiced_state = midi_max - midi_min + 1
    segments = _segment_path_to_notes(
        path,
        rms_arr,
        all_candidates,
        frame_times_ms,
        midi_min=midi_min,
        unvoiced_state=unvoiced_state,
        duration_ms=effective_duration_ms,
        min_note_ms=min_note_ms,
        min_silence_ms=cfg.min_silence_ms,
        max_gap_merge_ms=cfg.max_gap_merge_ms,
        split_repeated_notes=cfg.split_repeated_notes,
    )

    known_by_midi, known_norm_set = _build_known_code_lookup(cfg.known_codes)
    events: list[TimelineEvent] = []
    lrc_lines: list[str] = []
    detected_midis: list[int] = []
    unmatched_set: set[str] = set()
    note_count = 0
    clear_count = 0
    matched_notes = 0

    for idx, (m_val, st_ms, en_ms, ref_mf) in enumerate(segments, start=1):
        if m_val is None:
            clear_count += 1
            events.append(TimelineEvent(index=idx, start_ms=st_ms, end_ms=en_ms, code="", explicit_end=False))
            lrc_lines.append(format_lrc_timestamp(st_ms))
            continue

        detected_midis.append(m_val)
        if cfg.accidental_mode == "auto":
            code = known_by_midi.get(m_val) or midi_to_note_name(m_val, "sharp")
        elif cfg.accidental_mode == "natural":
            code = midi_to_note_name(m_val, "natural", ref_midi_float=ref_mf)
        else:
            code = midi_to_note_name(m_val, cfg.accidental_mode)

        note_count += 1
        if known_norm_set:
            if normalize_asset_code(code) in known_norm_set:
                matched_notes += 1
            else:
                unmatched_set.add(code)

        events.append(TimelineEvent(index=idx, start_ms=st_ms, end_ms=en_ms, code=code, explicit_end=False))
        lrc_lines.append(f"{format_lrc_timestamp(st_ms)}{code}")

    if note_count == 0:
        warnings.append("未能提取到持续稳定的单音片段，建议调低最短音长或切换「快速吐音」灵敏度重试。")

    matched_ratio = (round(matched_notes / note_count, 4) if (note_count > 0 and known_norm_set) else None)
    detected_min_note = midi_to_note_name(min(detected_midis), "sharp") if detected_midis else None
    detected_max_note = midi_to_note_name(max(detected_midis), "sharp") if detected_midis else None
    elapsed_ms = int(round((time.monotonic() - t0) * 1000))

    if on_progress is not None:
        on_progress(100, f"识别完成：共检测到 {note_count} 个音符、{clear_count} 处静音清屏。")

    return PitchDetectResult(
        events=events,
        lrc_text="\n".join(lrc_lines) + ("\n" if lrc_lines else ""),
        warnings=warnings,
        stats={
            "note_count": note_count,
            "clear_count": clear_count,
            "detected_min_note": detected_min_note,
            "detected_max_note": detected_max_note,
            "matched_ratio": matched_ratio,
            "unmatched_codes": sorted(unmatched_set),
            "elapsed_ms": elapsed_ms,
            "range_used": range_label,
        },
    )
