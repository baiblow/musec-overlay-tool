"""Unified desktop & web launcher for both local development and PyInstaller executables.

Default behavior (`--mode auto`):
- Starts the local FastAPI service on a free localhost port.
- Waits until `/api/health` responds 200 OK.
- Opens a native desktop window via `pywebview` (with native Save-As dialogs and no
  console window in packaged builds).
- Automatically falls back to opening the system browser if WebView2 / pywebview
  is unavailable (or when `--mode browser` is specified).
- Supports `--no-browser` / `--no-window` for headless server or automated testing.
"""

from __future__ import annotations

import argparse
import ctypes
from pathlib import Path
import shutil
import sys
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from app.jobs import JobManager
from app.main import create_app
from app.packs import PackManager
from app.renderer import terminate_active_ffmpeg_processes
from app.runtime import (
    find_available_port,
    get_log_file,
    get_packs_dir,
    is_frozen,
    resolve_ffmpeg,
    resolve_ffprobe,
)


def _setup_windowed_stdio() -> None:
    """Prevent crashes when running under PyInstaller --noconsole (stdout/stderr is None)."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    log_path = get_log_file()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_stream = log_path.open("a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = log_stream
    if sys.stderr is None:
        sys.stderr = log_stream


def _show_error_dialog(title: str, message: str) -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
            return
        except Exception:
            pass
    print(f"[{title}] {message}", file=sys.stderr)


def _wait_until_ready(url: str, timeout_seconds: float = 20.0) -> bool:
    health_url = f"{url}/api/health"
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=0.5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.12)
    return False


def _normalize_dialog_path(result: object) -> str | None:
    if isinstance(result, str) and result.strip():
        return result.strip()
    if isinstance(result, (list, tuple)) and result:
        first = result[0]
        if isinstance(first, str) and first.strip():
            return first.strip()
    return None


class DesktopApi:
    """Bridge exposed to window.pywebview.api for native Save-As file dialogs."""

    def __init__(self, job_manager: JobManager) -> None:
        self._job_manager = job_manager
        self._window = None

    def bind_window(self, window) -> None:
        self._window = window

    def save_job_output(self, job_id: str) -> dict:
        import webview

        record = self._job_manager.get_job(job_id)
        if record is None or record.output_path is None or not record.output_path.is_file():
            return {"saved": False, "error": "合成视频尚未就绪或已被清理。"}
        if self._window is None:
            return {"saved": False, "error": "桌面窗口未初始化。"}

        save_kind = getattr(webview, "FileDialog", None)
        dialog_type = save_kind.SAVE if save_kind is not None else webview.SAVE_DIALOG
        chosen = self._window.create_file_dialog(
            dialog_type,
            save_filename=f"overlay_{job_id}.mp4",
            file_types=("MP4 视频 (*.mp4)", "所有文件 (*.*)"),
        )
        dest_str = _normalize_dialog_path(chosen)
        if not dest_str:
            return {"saved": False, "cancelled": True}

        dest = Path(dest_str)
        if dest.suffix.lower() != ".mp4":
            dest = dest.with_suffix(".mp4")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record.output_path, dest)
        return {"saved": True, "path": str(dest)}

    def save_text_file(self, filename: str, content: str) -> dict:
        import webview

        if self._window is None:
            return {"saved": False, "error": "桌面窗口未初始化。"}

        safe_name = Path(filename).name or "timeline.lrc"
        ext = Path(safe_name).suffix.lower()
        file_types = (
            ("LRC 单时间戳文件 (*.lrc)", "所有文件 (*.*)")
            if ext == ".lrc"
            else ("SRT 字幕时间轴 (*.srt)", "所有文件 (*.*)")
        )
        save_kind = getattr(webview, "FileDialog", None)
        dialog_type = save_kind.SAVE if save_kind is not None else webview.SAVE_DIALOG
        chosen = self._window.create_file_dialog(
            dialog_type,
            save_filename=safe_name,
            file_types=file_types,
        )
        dest_str = _normalize_dialog_path(chosen)
        if not dest_str:
            return {"saved": False, "cancelled": True}

        dest = Path(dest_str)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        return {"saved": True, "path": str(dest)}


def _build_uvicorn_config(fastapi_app, host: str, port: int) -> uvicorn.Config:
    has_tty = bool(sys.stdout and hasattr(sys.stdout, "isatty") and sys.stdout.isatty())
    return uvicorn.Config(
        fastapi_app,
        host=host,
        port=port,
        log_level="info" if has_tty else "warning",
        log_config=None if not has_tty else uvicorn.config.LOGGING_CONFIG,
    )


def _run_desktop_window(url: str, server: uvicorn.Server, job_manager: JobManager) -> bool:
    """Launch native pywebview window. Returns False if pywebview/GUI cannot start.

    Only signals `server.should_exit = True` when the desktop window actually opened and
    closed normally; initialization failures leave the local HTTP server running so
    `--mode auto` can seamlessly fall back to the system browser (B5-01).
    """
    try:
        import webview
    except Exception:
        return False

    try:
        webview.settings["ALLOW_DOWNLOADS"] = True
        api = DesktopApi(job_manager)
        window = webview.create_window(
            title="GVMTCT",
            url=url,
            js_api=api,
            width=1320,
            height=860,
            min_size=(960, 680),
            text_select=True,
        )
        api.bind_window(window)
        webview.start()
        server.should_exit = True
        return True
    except Exception as exc:
        print(f"桌面窗口模式初始化失败，自动回退浏览器模式：{exc}", file=sys.stderr)
        return False


def _wait_server_thread_interruptible(server_thread: threading.Thread, server: uvicorn.Server) -> None:
    """Wait on the uvicorn thread while remaining responsive to Ctrl+C on Windows (B5-02)."""
    try:
        while server_thread.is_alive():
            server_thread.join(timeout=0.5)
    except KeyboardInterrupt:
        server.should_exit = True
        server_thread.join(timeout=3.0)


def main() -> None:
    _setup_windowed_stdio()

    parser = argparse.ArgumentParser(description="启动通用视频素材贴图合成工具")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8000, help="首选端口（被占用时自动顺延）")
    parser.add_argument(
        "--mode",
        choices=("auto", "desktop", "browser"),
        default="auto",
        help="启动模式：auto（优先桌面窗口）/ desktop / browser",
    )
    parser.add_argument("--no-browser", "--no-window", dest="headless", action="store_true", help="仅启动后台服务，不弹窗口/浏览器")
    args = parser.parse_args()

    try:
        port = find_available_port(preferred=args.port, host=args.host)
        url = f"http://{args.host}:{port}"

        ffmpeg = resolve_ffmpeg()
        ffprobe = resolve_ffprobe()
        packs_dir = get_packs_dir()

        print("=" * 60)
        print("  GVMTCT — 通用视频素材贴图合成工具")
        print(f"  访问地址: {url}")
        print(f"  素材包目录: {packs_dir}")
        print(f"  FFmpeg  : {'已就绪 (' + ffmpeg.source + ')' if ffmpeg.available else '未找到!'}")
        print(f"  FFprobe : {'已就绪 (' + ffprobe.source + ')' if ffprobe.available else '未找到!'}")
        print("=" * 60)

        if is_frozen() and not (ffmpeg.available and ffprobe.available) and not args.headless:
            _show_error_dialog(
                "缺少内置组件",
                "未找到随程序自带的 bin/ffmpeg.exe 或 bin/ffprobe.exe。\n\n"
                "请保持整个程序文件夹完整（不要把 .exe 单独拖到桌面运行）。",
            )
            return

        job_manager = JobManager()
        pack_manager = PackManager(packs_dir)
        browser_shutdown_enabled = {"enabled": args.mode == "browser" and not args.headless}
        server_holder: dict[str, uvicorn.Server | None] = {"server": None}

        def _request_server_shutdown() -> None:
            terminate_active_ffmpeg_processes()
            active_server = server_holder["server"]
            if active_server is not None:
                active_server.should_exit = True

        fastapi_app = create_app(
            job_manager=job_manager,
            pack_manager=pack_manager,
            shutdown_callback=_request_server_shutdown,
            can_shutdown=lambda: browser_shutdown_enabled["enabled"],
        )
        config = _build_uvicorn_config(fastapi_app, host=args.host, port=port)
        server = uvicorn.Server(config)
        server_holder["server"] = server

        if args.headless:
            server.run()
            return

        if args.mode in ("auto", "desktop"):
            server_thread = threading.Thread(target=server.run, daemon=True)
            server_thread.start()
            if not _wait_until_ready(url, timeout_seconds=20.0):
                server.should_exit = True
                raise RuntimeError("本地服务在 20 秒内未能就绪。")

            opened_desktop = _run_desktop_window(url, server, job_manager)
            if opened_desktop:
                server_thread.join(timeout=3.0)
                return

            # Fallback to system browser if desktop window failed under --mode auto
            if args.mode == "desktop":
                server.should_exit = True
                server_thread.join(timeout=3.0)
                raise RuntimeError("桌面窗口模式启动失败，请改用 --mode browser 启动。")
            browser_shutdown_enabled["enabled"] = True
            webbrowser.open(url)
            _wait_server_thread_interruptible(server_thread, server)
            return

        # Browser mode
        def _open_browser_worker() -> None:
            _wait_until_ready(url, timeout_seconds=20.0)
            webbrowser.open(url)

        threading.Thread(target=_open_browser_worker, daemon=True).start()
        server.run()
    except Exception as exc:
        msg = f"程序启动失败：{exc}"
        print(msg, file=sys.stderr)
        if is_frozen() and not args.headless:
            _show_error_dialog("启动失败", f"{msg}\n\n详细日志位于：{get_log_file()}")
        raise
    finally:
        terminate_active_ffmpeg_processes()


if __name__ == "__main__":
    main()
