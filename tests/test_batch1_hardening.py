"""Regression tests for Spec 004 Batch 1 + Spec 006 recursive folder priority & renderer no-window."""

from __future__ import annotations

from pathlib import Path
import subprocess
from unittest.mock import MagicMock, patch

from PIL import Image
import pytest

from app.assets import AssetCatalog, DirectoryAssetSource
from app.models import LayoutConfig, PreparedAssetCache, VideoInfo
from app.renderer import _hidden_subprocess_kwargs, probe_video, render_overlay_video
from app.srt_parser import CLEAR_SCREEN_TOKENS, is_clear_code, parse_srt_text
from fractions import Fraction


def _write_png(path: Path, rgb: tuple[int, int, int]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (24, 24), (*rgb, 255)).save(path, format="PNG")
    return path


def _write_gif(path: Path, rgb: tuple[int, int, int]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (24, 24), (*rgb, 255)).save(path, format="GIF")
    return path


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

    bad_res = parse_srt_text("01:65:00,000 --> 01:66:00,000\nA1\n")
    assert bad_res.events == []
    assert bad_res.warnings


def test_b1_04_trailing_clear_screen_truncates_dual_segment_without_default_end_ms() -> None:
    """B1-04: trailing empty clear-screen must truncate overlapping dual segment even when default_end_ms=None."""
    text = "1\n00:00:01,000 --> 00:00:05,000\nA1\n\n[00:03.00]\n"
    res = parse_srt_text(text, default_end_ms=None)
    assert [(e.start_ms, e.end_ms, e.code) for e in res.events] == [(1000, 3000, "A1")]

    text_kw = "1\n00:00:01,000 --> 00:00:05,000\nA1\n\n[00:03.00]none\n"
    res_kw = parse_srt_text(text_kw, default_end_ms=None)
    assert [(e.start_ms, e.end_ms, e.code) for e in res_kw.events] == [(1000, 3000, "A1")]


def test_spec006_recursive_scan_depth_priority_limits_and_relative_warnings(tmp_path: Path) -> None:
    """Spec 006 AC-5: outer PNG beats nested GIF; same-depth GIF beats PNG; hidden dirs & max limits guarded."""
    root = tmp_path / "assets"
    root_a1 = _write_png(root / "A1.png", (220, 0, 0))
    _write_gif(root / "backup" / "A1.gif", (0, 220, 0))
    sub_b2_gif = _write_gif(root / "sub" / "B2.gif", (0, 0, 220))
    _write_png(root / "sub" / "B2.png", (10, 10, 10))
    _write_png(root / ".git" / "SKIP.png", (1, 2, 3))
    _write_png(root / "node_modules" / "SKIP2.png", (1, 2, 3))
    _write_png(root / "d1" / "d2" / "d3" / "DEEP.png", (5, 5, 5))

    src = DirectoryAssetSource(root, recursive=True, max_files=100, max_depth=2)
    catalog = AssetCatalog.from_source(src)

    assert catalog.resolve("A1") == root_a1, "Shallow root PNG must beat nested backup GIF"
    assert catalog.resolve("B2") == sub_b2_gif, "Same-depth GIF must beat PNG"
    assert catalog.resolve("SKIP") is None
    assert catalog.resolve("SKIP2") is None
    assert catalog.resolve("DEEP") is None
    assert any("backup/A1.gif" in w for w in catalog.warnings)
    assert any("超过最大子目录深度" in w for w in catalog.warnings)

    # max_files truncation warning
    many = tmp_path / "many"
    for idx in range(5):
        _write_png(many / f"IMG{idx}.png", (idx * 20, 10, 10))
    limited = AssetCatalog.from_source(DirectoryAssetSource(many, recursive=True, max_files=3))
    assert len(limited.mapping) == 3
    assert any("超过上限 3 张" in w for w in limited.warnings)


def test_spec006_renderer_hides_console_window_on_win32(tmp_path: Path) -> None:
    """Spec 006 AC-6: probe_video and render_overlay_video must pass CREATE_NO_WINDOW on Windows."""
    fake_video = tmp_path / "in.mp4"
    fake_video.write_bytes(b"fake")
    out_video = tmp_path / "out.mp4"

    with patch("app.renderer.sys.platform", "win32"):
        kw = _hidden_subprocess_kwargs()
        assert kw.get("creationflags") == getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

        fake_run = MagicMock()
        fake_run.returncode = 0
        fake_run.stdout = (
            '{"streams":[{"codec_type":"video","width":160,"height":120,'
            '"avg_frame_rate":"10/1","r_frame_rate":"10/1"}],'
            '"format":{"duration":"0.2"}}'
        )
        fake_run.stderr = ""
        with patch("app.renderer.subprocess.run", return_value=fake_run) as m_run:
            probe_video(fake_video)
            assert m_run.call_args.kwargs.get("creationflags") == getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

        fake_proc = MagicMock()
        fake_proc.poll.return_value = 0
        fake_proc.wait.return_value = 0
        fake_proc.returncode = 0
        fake_proc.stdin = MagicMock()
        fake_proc.stderr = MagicMock()
        fake_proc.stderr.readline.side_effect = [b""]
        with patch("app.renderer.subprocess.Popen", return_value=fake_proc) as m_popen:
            info = VideoInfo(
                width=160,
                height=120,
                fps=Fraction(10, 1),
                duration_ms=200,
                total_frames=2,
                has_audio=False,
            )
            cache = PreparedAssetCache(
                canvas_width=2,
                canvas_height=2,
                empty_frame=bytes(16),
                assets={},
                missing_codes=[],
                warnings=[],
                estimated_bytes=16,
            )
            render_overlay_video(
                video_path=fake_video,
                events=[],
                asset_cache=cache,
                layout=LayoutConfig(),
                output_path=out_video,
                video_info=info,
            )
            assert m_popen.call_args.kwargs.get("creationflags") == getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
