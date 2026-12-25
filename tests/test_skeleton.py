"""Skeleton verification tests aligned with Constitution C2, C6 & Spec 006."""

from __future__ import annotations

import ast
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.main import create_app
from app.models import LayoutConfig
from app.runtime import get_project_root, get_web_dir, get_work_root, resolve_ffmpeg, resolve_ffprobe


CORE_MODULES = (
    "app/models.py",
    "app/srt_parser.py",
    "app/assets.py",
    "app/renderer.py",
    "app/pitch_detector.py",
    "app/jobs.py",
    "app/runtime.py",
)


def test_core_modules_do_not_import_fastapi_or_starlette() -> None:
    """Constitution C6: core logic must stay decoupled from FastAPI/Starlette."""
    root = get_project_root()
    forbidden = {"fastapi", "starlette"}

    for rel_path in CORE_MODULES:
        tree = ast.parse((root / rel_path).read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])

        overlap = imported & forbidden
        assert not overlap, f"{rel_path} must not import web frameworks: {overlap}"


def test_packs_completely_removed() -> None:
    """Spec 006 AC-3: app/packs.py, packs/, and /api/packs* must be completely gone."""
    root = get_project_root()
    assert not (root / "app" / "packs.py").exists()
    assert not (root / "packs").exists()

    client = TestClient(create_app())
    assert client.get("/api/packs").status_code == 404
    assert "packs_dir" not in client.get("/api/health").json()


def test_layout_config_defaults_and_validation() -> None:
    """Constitution C2: top-left alignment default and positive scale validation."""
    cfg = LayoutConfig()
    assert cfg.align == "top_left"
    cfg.validate()

    with pytest.raises(ValueError):
        LayoutConfig(scale_mode="ratio", scale_ratio=0).validate()

    with pytest.raises(ValueError):
        LayoutConfig(scale_mode="box", target_width=200, target_height=None).validate()


def test_local_bundled_ffmpeg_and_paths() -> None:
    """Spec 001 AC-1: project-local bin/ provides ffmpeg and ffprobe."""
    ffmpeg = resolve_ffmpeg()
    ffprobe = resolve_ffprobe()
    assert ffmpeg.available, f"ffmpeg missing: {ffmpeg}"
    assert ffprobe.available, f"ffprobe missing: {ffprobe}"
    assert ffmpeg.source == "project_bin"
    assert ffprobe.source == "project_bin"
    assert (get_web_dir() / "index.html").is_file()
    assert get_work_root().is_dir()


def test_health_and_index_endpoints() -> None:
    """Health endpoint reports local FFmpeg readiness and root serves native HTML."""
    client = TestClient(create_app())

    health = client.get("/api/health")
    assert health.status_code == 200
    payload = health.json()
    assert payload["status"] == "ok"
    assert payload["ffmpeg"]["available"] is True
    assert payload["ffmpeg"]["source"] == "project_bin"
    assert payload["ffprobe"]["available"] is True
    assert payload["ffprobe"]["source"] == "project_bin"

    index = client.get("/")
    assert index.status_code == 200
    assert "通用视频素材贴图合成工具" in index.text
