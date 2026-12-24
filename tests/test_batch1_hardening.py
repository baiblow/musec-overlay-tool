"""Regression tests for Spec 004 Batch 1 (B1-01 through B1-05)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image
import pytest

from app.models import LayoutConfig
from app.packs import PackManager, is_safe_pack_name
from app.srt_parser import CLEAR_SCREEN_TOKENS, is_clear_code, parse_srt_text


def _png_bytes(rgb: tuple[int, int, int], size: tuple[int, int] = (24, 24)) -> bytes:
    buf = BytesIO()
    Image.new("RGBA", size, (*rgb, 255)).save(buf, format="PNG")
    return buf.getvalue()


def _gif_bytes(rgb: tuple[int, int, int], size: tuple[int, int] = (24, 24)) -> bytes:
    buf = BytesIO()
    Image.new("RGBA", size, (*rgb, 255)).save(buf, format="GIF")
    return buf.getvalue()


def test_b1_01_layout_rejects_nan_and_infinity_scale_ratio() -> None:
    """B1-01: NaN and +/-Infinity scale_ratio must be rejected by LayoutConfig.validate()."""
    for bad_ratio in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError, match="有限数字"):
            LayoutConfig(scale_mode="ratio", scale_ratio=bad_ratio).validate()


def test_b1_02_srt_parser_normalizes_all_clear_screen_keywords() -> None:
    """B1-02: all frontend CLEAR_TOKENS act as screen-clear markers in LRC, plain, and SRT."""
    assert CLEAR_SCREEN_TOKENS == frozenset({"-", "空", "清屏", "clear", "none", "blank"})
    for token in ("-", "空", "清屏", "CLEAR", "None", "blank", "  "):
        assert is_clear_code(token)
        lrc = f"[00:00.50]A1\n[00:01.50]{token}\n[00:02.50]B2\n"
        res = parse_srt_text(lrc, default_end_ms=4000)
        assert res.warnings == [], f"Unexpected warnings for {token!r}: {res.warnings}"
        assert [(e.start_ms, e.end_ms, e.code) for e in res.events] == [
            (500, 1500, "A1"),
            (2500, 4000, "B2"),
        ]

    # Dual-timestamp SRT block with clear keyword carves out earlier overlapping segment
    srt = (
        "1\n00:00:00,500 --> 00:00:04,000\nA1\n\n"
        "2\n00:00:01,500 --> 00:00:02,500\nCLEAR\n"
    )
    res_srt = parse_srt_text(srt)
    assert [(e.start_ms, e.end_ms, e.code) for e in res_srt.events] == [
        (500, 1500, "A1"),
        (2500, 4000, "A1"),
    ]


def test_b1_03_long_duration_lrc_over_100_minutes_parses_cleanly() -> None:
    """B1-03: >=100 minute LRC timestamps exported by frontend must parse without loss."""
    lrc = "[100:00.000]A1\n[100:05.500]-\n[125:30.250]B2\n"
    res = parse_srt_text(lrc, default_end_ms=8_000_000)
    assert res.warnings == [], res.warnings
    assert [(e.start_ms, e.end_ms, e.code) for e in res.events] == [
        (6_000_000, 6_005_500, "A1"),
        (7_530_250, 8_000_000, "B2"),
    ]

    # Invalid minutes >= 60 when hours are explicitly given must still be rejected
    bad_res = parse_srt_text("01:65:00,000 --> 01:66:00,000\nA1\n")
    assert bad_res.events == []
    assert bad_res.warnings


def test_b1_04_trailing_clear_screen_truncates_dual_segment_without_default_end_ms() -> None:
    """B1-04: trailing empty clear-screen must truncate overlapping dual segment even when default_end_ms=None."""
    text = "1\n00:00:01,000 --> 00:00:05,000\nA1\n\n[00:03.00]\n"
    res = parse_srt_text(text, default_end_ms=None)
    assert [(e.start_ms, e.end_ms, e.code) for e in res.events] == [(1000, 3000, "A1")]

    # Clear-screen keyword at end without video duration also works
    text_kw = "1\n00:00:01,000 --> 00:00:05,000\nA1\n\n[00:03.00]none\n"
    res_kw = parse_srt_text(text_kw, default_end_ms=None)
    assert [(e.start_ms, e.end_ms, e.code) for e in res_kw.events] == [(1000, 3000, "A1")]


def test_b1_05_pack_validation_reserved_names_smart_overwrite_and_revision(tmp_path: Path) -> None:
    """B1-05 (DEC-2): reject reserved names with extensions & corrupt images; replace stale same-stem ext; track revision."""
    assert not is_safe_pack_name("CON.pack")
    assert not is_safe_pack_name("nul.theme")
    assert not is_safe_pack_name("COM1.test")
    assert is_safe_pack_name("theme.v1")

    pm = PackManager(tmp_path / "packs")

    # Corrupt image rejected before creating pack directory
    with pytest.raises(ValueError, match="A1.png"):
        pm.create_or_update_pack("badpack", [("A1.png", b"NOT_AN_IMAGE")])
    assert not (tmp_path / "packs" / "badpack").exists()

    # Initial upload: A1.gif + B2.png
    info1 = pm.create_or_update_pack("theme1", [("A1.gif", _gif_bytes((0, 220, 0))), ("B2.png", _png_bytes((0, 0, 220)))])
    assert info1.code_to_filename == {"A1": "A1.gif", "B2": "B2.png"}
    assert len(info1.revision) == 16

    # Update same pack with A1.png -> old A1.gif removed, B2.png preserved, revision changed!
    info2 = pm.create_or_update_pack("theme1", [("A1.png", _png_bytes((220, 0, 0)))])
    assert info2.code_to_filename == {"A1": "A1.png", "B2": "B2.png"}
    assert info2.warnings == []
    assert not (tmp_path / "packs" / "theme1" / "A1.gif").exists()
    assert info2.revision != info1.revision

    # Overwrite A1.png with different pixels -> revision must change even within same tick
    info3 = pm.create_or_update_pack("theme1", [("A1.png", _png_bytes((123, 45, 67)))])
    assert info3.revision != info2.revision
