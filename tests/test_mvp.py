"""Comprehensive unit and real-FFmpeg end-to-end tests for Spec 001 (AC-1 through AC-7)."""

from __future__ import annotations

from pathlib import Path
import subprocess
import time

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.assets import AssetCatalog, MemoryLimitError, prepare_asset_cache
from app.jobs import JobManager
from app.main import create_app
from app.models import LayoutConfig
from app.renderer import probe_video, render_overlay_video
from app.runtime import resolve_ffmpeg
from app.srt_parser import parse_srt_bytes


def _make_solid_video(
    output_path: Path,
    *,
    width: int = 320,
    height: int = 240,
    fps: int = 20,
    duration_sec: float = 4.0,
    color: str = "0x1040B0",
    with_audio: bool = True,
) -> Path:
    ffmpeg = resolve_ffmpeg()
    assert ffmpeg.available and ffmpeg.path is not None
    cmd = [
        str(ffmpeg.path),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"color=c={color}:s={width}x{height}:r={fps}:d={duration_sec}",
    ]
    if with_audio:
        cmd.extend(
            [
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency=440:duration={duration_sec}",
                "-c:a",
                "aac",
            ]
        )
    cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", str(output_path)])
    subprocess.run(cmd, check=True)
    return output_path


def _extract_frame_rgb(video_path: Path, timestamp_sec: float, out_png: Path) -> Image.Image:
    ffmpeg = resolve_ffmpeg()
    assert ffmpeg.available and ffmpeg.path is not None
    cmd = [
        str(ffmpeg.path),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{timestamp_sec:.3f}",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        str(out_png),
    ]
    subprocess.run(cmd, check=True)
    with Image.open(out_png) as im:
        return im.convert("RGB")


def _make_half_transparent_png(path: Path, width: int = 120, height: int = 60) -> Path:
    """Left half opaque red (230, 30, 30, 255), right half fully transparent (0, 0, 0, 0)."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for x in range(width // 2):
        for y in range(height):
            img.putpixel((x, y), (230, 30, 30, 255))
    img.save(path, format="PNG")
    return path


def _make_two_frame_gif(path: Path, width: int = 60, height: int = 120, frame_ms: int = 200) -> Path:
    """Frame 0: top half opaque green, bottom transparent; Frame 1: bottom half opaque yellow, top transparent."""
    f0 = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for x in range(width):
        for y in range(height // 2):
            f0.putpixel((x, y), (30, 210, 50, 255))

    f1 = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for x in range(width):
        for y in range(height // 2, height):
            f1.putpixel((x, y), (240, 220, 30, 255))

    f0.save(
        path,
        format="GIF",
        save_all=True,
        append_images=[f1],
        duration=[frame_ms, frame_ms],
        loop=0,
        disposal=2,
    )
    return path


def test_srt_parser_encodings_whitespace_and_overlaps() -> None:
    """AC-2: UTF-8-BOM, GBK, trimming whitespace, and deterministic overlap resolution."""
    bom_srt = (
        "\ufeff1\r\n"
        "00:00:01,000 --> 00:00:04,000\r\n"
        "  alpha  \r\n\r\n"
        "2\r\n"
        "00:00:02,000 --> 00:00:03,000\r\n"
        " beta \r\n"
    ).encode("utf-8")

    res = parse_srt_bytes(bom_srt)
    assert [(e.start_ms, e.end_ms, e.code) for e in res.events] == [
        (1000, 2000, "alpha"),
        (2000, 3000, "beta"),
        (3000, 4000, "alpha"),
    ]
    assert any("重叠" in w for w in res.warnings)

    gbk_srt = "1\n00:00:00,500 --> 00:00:01,500\n  和弦A \n".encode("gbk")
    gbk_res = parse_srt_bytes(gbk_srt)
    assert len(gbk_res.events) == 1
    assert gbk_res.events[0].code == "和弦A"
    assert any("GBK" in w for w in gbk_res.warnings)


def test_asset_cache_top_left_alignment_safety_and_memory_guard(tmp_path: Path) -> None:
    """C2, C3, C5: unified canvas top-left alignment, GIF priority, path safety, memory guardrail."""
    _make_half_transparent_png(tmp_path / "wide.png", width=120, height=60)
    _make_two_frame_gif(tmp_path / "tall.gif", width=60, height=120, frame_ms=200)
    # Same stem static image should yield to GIF with a warning
    Image.new("RGBA", (40, 40), (255, 255, 255, 255)).save(tmp_path / "tall.png")

    catalog = AssetCatalog.from_directory(tmp_path)
    assert catalog.resolve("tall") == tmp_path / "tall.gif"
    assert catalog.resolve("../evil") is None
    assert any("多个同名文件" in w for w in catalog.warnings)

    layout = LayoutConfig(x=20, y=30, scale_mode="ratio", scale_ratio=1.0, align="top_left")
    cache = prepare_asset_cache(catalog, ["wide", "tall", "../evil", "nonexistent"], layout)

    # Unified bounding box should be max(120, 60) x max(60, 120) = 120x120
    assert (cache.canvas_width, cache.canvas_height) == (120, 120)
    assert len(cache.empty_frame) == 120 * 120 * 4
    assert set(cache.missing_codes) == {"../evil", "nonexistent"}

    # Check top-left alignment on 'wide' (120x60 inside 120x120):
    wide_img = Image.frombytes("RGBA", (120, 120), cache.assets["wide"].frames[0])
    assert wide_img.getpixel((10, 10))[3] == 255  # top-left opaque red
    assert wide_img.getpixel((100, 10))[3] == 0  # right half transparent
    assert wide_img.getpixel((10, 90))[3] == 0   # below 60px stays transparent (top-left aligned!)

    # Check GIF disposal=2 didn't ghost frame 0 green into frame 1 top half:
    gif_f0 = Image.frombytes("RGBA", (120, 120), cache.assets["tall"].frames[0])
    gif_f1 = Image.frombytes("RGBA", (120, 120), cache.assets["tall"].frames[1])
    assert gif_f0.getpixel((10, 10))[1] > 180 and gif_f0.getpixel((10, 10))[3] == 255
    assert gif_f0.getpixel((10, 90))[3] == 0
    assert gif_f1.getpixel((10, 10))[3] == 0     # top half cleared cleanly!
    assert gif_f1.getpixel((10, 90))[0] > 200 and gif_f1.getpixel((10, 90))[3] == 255

    # Memory guardrail (AC-5): tiny limit must trigger clear MemoryLimitError
    with pytest.raises(MemoryLimitError, match="安全上限"):
        prepare_asset_cache(
            catalog,
            ["wide", "tall"],
            LayoutConfig(scale_mode="width", target_width=1000),
            max_memory_mb=1,
        )


def test_end_to_end_http_render_with_audio_png_gif_reset_and_missing_code(tmp_path: Path) -> None:
    """AC-3, AC-4, AC-5: real HTTP upload -> pipe render -> pixel & ffprobe verification."""
    src_video = _make_solid_video(tmp_path / "src.mp4", width=320, height=240, fps=20, duration_sec=4.0, with_audio=True)
    png_path = _make_half_transparent_png(tmp_path / "wide.png", width=120, height=60)
    gif_path = _make_two_frame_gif(tmp_path / "tall.gif", width=60, height=120, frame_ms=200)

    srt_content = (
        "1\n00:00:00,500 --> 00:00:01,200\nwide\n\n"
        "2\n00:00:01,500 --> 00:00:02,200\ntall\n\n"
        "3\n00:00:02,500 --> 00:00:03,000\ntall\n\n"
        "4\n00:00:03,200 --> 00:00:03,800\nmissing_sticker\n"
    ).encode("utf-8")

    manager = JobManager(work_root=tmp_path / "jobs")
    client = TestClient(create_app(job_manager=manager))

    with src_video.open("rb") as fv, png_path.open("rb") as fpng, gif_path.open("rb") as fgif:
        resp = client.post(
            "/api/jobs",
            data={"x": "40", "y": "50", "scale_mode": "ratio", "scale_ratio": "1.0"},
            files=[
                ("video", ("src.mp4", fv, "video/mp4")),
                ("srt", ("timeline.srt", srt_content, "text/plain")),
                ("assets", ("wide.png", fpng, "image/png")),
                ("assets", ("tall.gif", fgif, "image/gif")),
            ],
        )

    assert resp.status_code == 202, resp.text
    job_id = resp.json()["job_id"]

    deadline = time.time() + 30.0
    final_data = None
    while time.time() < deadline:
        poll = client.get(f"/api/jobs/{job_id}")
        assert poll.status_code == 200
        final_data = poll.json()
        if final_data["status"] in ("completed", "failed"):
            break
        time.sleep(0.1)

    assert final_data is not None
    assert final_data["status"] == "completed", f"Job failed: {final_data}"
    assert final_data["missing_codes"] == ["missing_sticker"]

    out_resp = client.get(f"/api/jobs/{job_id}/output")
    assert out_resp.status_code == 200
    assert out_resp.headers["content-type"] == "video/mp4"
    rendered_mp4 = tmp_path / "downloaded.mp4"
    rendered_mp4.write_bytes(out_resp.content)

    # Probe rendered MP4 properties
    info = probe_video(rendered_mp4)
    assert (info.width, info.height) == (320, 240)
    assert info.has_audio is True
    assert info.audio_codec == "aac"
    assert abs(info.duration_ms - 4000) <= 200

    # Verify pixel format is browser-compatible yuv420p
    ffprobe_out = subprocess.check_output(
        [
            str(resolve_ffmpeg().path.parent / "ffprobe.exe"),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,pix_fmt",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(rendered_mp4),
        ],
        text=True,
    ).strip().splitlines()
    assert ffprobe_out == ["h264", "yuv420p"]

    def is_blue_bg(rgb: tuple[int, int, int]) -> bool:
        r, g, b = rgb
        return b > 140 and r < 50 and g < 90

    # t=0.2s: gap -> pure blue background at overlay spot
    f_gap = _extract_frame_rgb(rendered_mp4, 0.2, tmp_path / "f_gap.png")
    assert is_blue_bg(f_gap.getpixel((55, 65)))

    # t=0.8s: 'wide.png' at (40, 50) -> left half red, right half transparent (blue), below y+60 blue
    f_png = _extract_frame_rgb(rendered_mp4, 0.8, tmp_path / "f_png.png")
    r, g, b = f_png.getpixel((55, 65))
    assert r > 180 and g < 80 and b < 80, f"Expected red opaque PNG pixel, got {(r, g, b)}"
    assert is_blue_bg(f_png.getpixel((135, 65))), "Transparent PNG region turned non-background!"
    assert is_blue_bg(f_png.getpixel((55, 140))), "Area below top-left wide PNG should stay background!"

    # t=1.6s: GIF segment 1, elapsed=100ms -> Frame 0 (top green, bottom blue)
    f_gif1_a = _extract_frame_rgb(rendered_mp4, 1.6, tmp_path / "f_gif1_a.png")
    r, g, b = f_gif1_a.getpixel((55, 65))
    assert g > 160 and r < 90, f"Expected green GIF frame 0, got {(r, g, b)}"
    assert is_blue_bg(f_gif1_a.getpixel((55, 140)))

    # t=1.8s: GIF segment 1, elapsed=300ms -> Frame 1 (top blue, bottom yellow)
    f_gif1_b = _extract_frame_rgb(rendered_mp4, 1.8, tmp_path / "f_gif1_b.png")
    assert is_blue_bg(f_gif1_b.getpixel((55, 65))), "GIF disposal left ghosting in top half!"
    r, g, b = f_gif1_b.getpixel((55, 140))
    assert r > 180 and g > 170 and b < 80, f"Expected yellow GIF frame 1, got {(r, g, b)}"

    # t=2.6s: GIF segment 2 started at 2.5s -> elapsed=100ms -> MUST reset to Frame 0 (green)!
    f_gif2_reset = _extract_frame_rgb(rendered_mp4, 2.6, tmp_path / "f_gif2_reset.png")
    r, g, b = f_gif2_reset.getpixel((55, 65))
    assert g > 160 and r < 90, f"Expected GIF reset to frame 0 green, got {(r, g, b)}"

    # t=3.5s: missing_sticker -> pure blue background
    f_missing = _extract_frame_rgb(rendered_mp4, 3.5, tmp_path / "f_missing.png")
    assert is_blue_bg(f_missing.getpixel((55, 65)))

    manager.shutdown()


def test_render_video_without_audio_succeeds(tmp_path: Path) -> None:
    """AC-4: source videos without audio streams must render cleanly without -c:a copy errors."""
    silent_video = _make_solid_video(
        tmp_path / "silent.mp4",
        width=240,
        height=180,
        fps=15,
        duration_sec=1.5,
        with_audio=False,
    )
    _make_half_transparent_png(tmp_path / "badge.png", width=80, height=40)

    srt = parse_srt_bytes(b"1\n00:00:00,200 --> 00:00:01,200\nbadge\n")
    layout = LayoutConfig(x=10, y=10, scale_mode="width", target_width=60)
    catalog = AssetCatalog.from_directory(tmp_path)
    cache = prepare_asset_cache(catalog, [e.code for e in srt.events], layout)

    out_path = tmp_path / "silent_out.mp4"
    result = render_overlay_video(silent_video, srt.events, cache, layout, out_path)
    assert result.output_path.is_file()
    out_info = probe_video(out_path)
    assert out_info.has_audio is False
    assert (out_info.width, out_info.height) == (240, 180)
