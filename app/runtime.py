"""Runtime path and binary resolution for dev and PyInstaller portable builds.

Satisfies Constitution C6:
- Never hardcode 'ffmpeg' / 'ffprobe' or relative 'web' paths.
- Never write temporary runtime files into the application installation directory.
- Resolve user-manageable local packs/ folder cleanly next to the executable or project root.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

BinarySource = Literal["env_override", "bundled", "project_bin", "system_path", "missing"]


@dataclass(frozen=True)
class BinaryResolution:
    """Resolved path and discovery origin for an external CLI executable."""

    name: str
    path: Path | None
    source: BinarySource

    @property
    def available(self) -> bool:
        return self.path is not None and self.path.is_file()


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller frozen bundle."""
    return bool(getattr(sys, "frozen", False))


def get_project_root() -> Path:
    """Return project root in dev mode, or executable directory when frozen."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_bundle_root() -> Path:
    """Return the root directory containing bundled read-only data (web/, bin/)."""
    if is_frozen():
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass).resolve()
        return Path(sys.executable).resolve().parent
    return get_project_root()


def get_web_dir() -> Path:
    """Locate the native HTML/CSS/JS directory across dev and packaged layouts."""
    candidates = [
        get_bundle_root() / "web",
        get_project_root() / "web",
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return candidates[0]


def get_work_root() -> Path:
    """Return a user-writable directory for job uploads, temp logs, and outputs."""
    override = os.environ.get("MUSEC_WORK_DIR")
    base = Path(override).expanduser() if override else Path(tempfile.gettempdir()) / "musec_overlay_demo"
    base.mkdir(parents=True, exist_ok=True)
    return base


def get_packs_dir() -> Path:
    """Return the local directory holding named sticker pack folders (packs/<pack_name>/).

    Defaults to `<exe_dir>/packs` when packaged or `<project_root>/packs` in dev mode,
    falling back to `<work_root>/packs` if the installation directory is read-only.
    """
    override = os.environ.get("MUSEC_PACKS_DIR")
    if override:
        packs_dir = Path(override).expanduser()
        packs_dir.mkdir(parents=True, exist_ok=True)
        return packs_dir

    preferred = get_project_root() / "packs"
    try:
        preferred.mkdir(parents=True, exist_ok=True)
        return preferred
    except OSError:
        fallback = get_work_root() / "packs"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def get_log_file() -> Path:
    """Return a writable log path used in windowed (--noconsole) desktop launches."""
    return get_work_root() / "app.log"


def open_folder_in_explorer(path: Path) -> bool:
    """Best-effort open a local folder in the OS file manager."""
    if not path.is_dir():
        return False
    try:
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
            return True
        if sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
            return True
        subprocess.Popen(["xdg-open", str(path)])
        return True
    except OSError:
        return False


def _resolve_binary(base_name: str, env_var: str) -> BinaryResolution:
    exe_name = f"{base_name}.exe" if os.name == "nt" else base_name

    # 1. Explicit environment variable override
    override = os.environ.get(env_var)
    if override:
        override_path = Path(override).expanduser()
        if override_path.is_file():
            return BinaryResolution(name=base_name, path=override_path.resolve(), source="env_override")

    # 2. Packaged portable bin/ (next to executable or inside _MEIPASS)
    if is_frozen():
        for root in (get_project_root(), get_bundle_root()):
            candidate = root / "bin" / exe_name
            if candidate.is_file():
                return BinaryResolution(name=base_name, path=candidate.resolve(), source="bundled")

    # 3. Project-local bin/ directory in dev mode
    local_candidate = get_project_root() / "bin" / exe_name
    if local_candidate.is_file():
        return BinaryResolution(name=base_name, path=local_candidate.resolve(), source="project_bin")

    # 4. System PATH fallback
    system_hit = shutil.which(base_name)
    if system_hit:
        return BinaryResolution(name=base_name, path=Path(system_hit).resolve(), source="system_path")

    return BinaryResolution(name=base_name, path=None, source="missing")


def resolve_ffmpeg() -> BinaryResolution:
    """Locate ffmpeg binary (project/bundled first, system PATH fallback)."""
    return _resolve_binary("ffmpeg", "MUSEC_FFMPEG_PATH")


def resolve_ffprobe() -> BinaryResolution:
    """Locate ffprobe binary (project/bundled first, system PATH fallback)."""
    return _resolve_binary("ffprobe", "MUSEC_FFPROBE_PATH")


def find_available_port(preferred: int = 8000, host: str = "127.0.0.1", max_attempts: int = 20) -> int:
    """Find a free localhost TCP port starting from preferred."""
    for port in range(preferred, preferred + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((host, port))
                return port
            except OSError:
                continue

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])
