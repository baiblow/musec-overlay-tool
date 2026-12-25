"""Unified desktop & web launcher for both local development and PyInstaller executables.

Default behavior (`--mode auto`):
- Starts the local FastAPI service on a free localhost port.
- Waits until `/api/health` responds 200 OK.
- Opens a native frameless desktop window via `pywebview` (Photoshop-style unified topbar,
  Win32 120Hz drag/resize loops, taskbar-safe maximize, native folder/save dialogs, and
  unsaved-changes close guard).
- Automatically falls back to opening the system browser if WebView2 / pywebview
  is unavailable (or when `--mode browser` is specified).
- Supports `--no-browser` / `--no-window` for headless server or automated testing.
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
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
from app.renderer import terminate_active_ffmpeg_processes
from app.runtime import (
    find_available_port,
    get_log_file,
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


def _get_cursor_pos() -> tuple[int, int]:
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return int(pt.x), int(pt.y)


def _get_window_rect(hwnd: int) -> tuple[int, int, int, int]:
    rect = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return int(rect.left), int(rect.top), int(rect.right), int(rect.bottom)


def _is_primary_mouse_down() -> bool:
    swapped = bool(ctypes.windll.user32.GetSystemMetrics(23))  # SM_SWAPBUTTON
    vk = 0x02 if swapped else 0x01  # VK_RBUTTON : VK_LBUTTON
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def _set_window_pos_no_zorder(hwnd: int, x: int, y: int, w: int, h: int) -> None:
    swp_nozorder = 0x0004
    swp_noactivate = 0x0010
    ctypes.windll.user32.SetWindowPos(
        hwnd,
        0,
        int(x),
        int(y),
        int(w),
        int(h),
        swp_nozorder | swp_noactivate,
    )


def _choose_timeline_content(dest: Path, lrc_content: str, srt_content: str | None) -> str:
    if dest.suffix.lower() == ".srt" and srt_content is not None:
        return srt_content
    return lrc_content


def _get_working_area_for_point(x: int, y: int) -> tuple[int, int, int, int] | None:
    """Thread-safe lookup of the monitor working area containing screen point (x, y)."""
    try:
        import System.Drawing as Drawing
        import System.Windows.Forms as WinForms

        wa = WinForms.Screen.FromPoint(Drawing.Point(int(x), int(y))).WorkingArea
        return int(wa.X), int(wa.Y), int(wa.Width), int(wa.Height)
    except Exception:
        return None


def _compute_restore_top_from_maximize(cursor_y: int, working_area_top: int | None) -> int:
    """Clamp restored top coordinate to the active monitor top (supports negative-Y upper displays)."""
    candidate = int(cursor_y - 16)
    if working_area_top is None:
        return candidate
    return max(int(working_area_top), candidate)


class DesktopApi:
    """Bridge exposed to window.pywebview.api for frameless window control, dialogs, and close guard."""

    _VALID_EDGES = frozenset({"n", "s", "e", "w", "ne", "nw", "se", "sw"})

    def __init__(self, job_manager: JobManager) -> None:
        self._job_manager = job_manager
        self._window = None
        self._lock = threading.Lock()
        self._is_maximized = False
        self._normal_bounds: tuple[int, int, int, int] | None = None
        self._cached_hwnd: int | None = None
        self._cached_min_size: tuple[int, int] = (960, 680)
        self._pointer_loop_active = False
        self._applying_bounds = False
        self._last_saved_timeline_path: Path | None = None
        self._dirty_state = {
            "timelineDirty": False,
            "layoutDirty": False,
            "unsavedOutput": False,
            "isRendering": False,
        }
        self._allow_close = False

    def bind_window(self, window) -> None:
        self._window = window

    def _get_native_form(self):
        if self._window is None:
            return None
        return getattr(self._window, "native", None)

    def _read_hwnd_on_ui_thread(self) -> int | None:
        form = self._get_native_form()
        if form is None:
            return None
        holder: dict[str, int | None] = {"hwnd": None}

        def _do() -> None:
            handle = getattr(form, "Handle", None)
            if handle is None:
                return
            try:
                holder["hwnd"] = int(handle.ToInt64())
            except Exception:
                try:
                    holder["hwnd"] = int(handle.ToInt32())
                except Exception:
                    holder["hwnd"] = None

        self._invoke_ui(_do)
        if holder["hwnd"] is not None:
            self._cached_hwnd = holder["hwnd"]
        return holder["hwnd"]

    def _get_hwnd(self) -> int | None:
        if self._cached_hwnd:
            return self._cached_hwnd
        return self._read_hwnd_on_ui_thread()

    def _invoke_ui(self, fn) -> None:
        form = self._get_native_form()
        if form is None:
            return
        try:
            import clr  # noqa: F401
            from System import Action

            if getattr(form, "InvokeRequired", False):
                form.Invoke(Action(fn))
            else:
                fn()
        except Exception:
            try:
                fn()
            except Exception:
                pass

    def _notify_max_state(self, maximized: bool) -> None:
        win = self._window
        if win is None or not hasattr(win, "evaluate_js"):
            return
        flag = "true" if maximized else "false"

        def _worker() -> None:
            try:
                win.evaluate_js(f"window.__gvmtctSyncMaxState && window.__gvmtctSyncMaxState({flag})")
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_working_area_maximize(self, anchor_point: tuple[int, int] | None = None) -> bool:
        form = self._get_native_form()
        if form is None:
            return False
        result_holder = {"maximized": self._is_maximized}

        def _do() -> None:
            import System.Drawing as Drawing
            import System.Windows.Forms as WinForms
            from System.Drawing import Rectangle

            self._applying_bounds = True
            try:
                if not self._is_maximized:
                    # When triggered via external Win+Up (WindowState == Maximized), form.Bounds is
                    # already fullscreen; prefer RestoreBounds so restore shrinks back accurately.
                    is_non_normal = form.WindowState != WinForms.FormWindowState.Normal
                    restore_b = getattr(form, "RestoreBounds", None) if is_non_normal else None
                    b = restore_b if (restore_b is not None and restore_b.Width > 100 and restore_b.Height > 100) else form.Bounds
                    if b.Width > 100 and b.Height > 100:
                        self._normal_bounds = (int(b.X), int(b.Y), int(b.Width), int(b.Height))
                if form.WindowState != WinForms.FormWindowState.Normal:
                    form.WindowState = WinForms.FormWindowState.Normal
                if anchor_point is not None:
                    wa = WinForms.Screen.FromPoint(
                        Drawing.Point(int(anchor_point[0]), int(anchor_point[1]))
                    ).WorkingArea
                else:
                    wa = WinForms.Screen.FromControl(form).WorkingArea
                form.Bounds = Rectangle(int(wa.X), int(wa.Y), int(wa.Width), int(wa.Height))
                self._is_maximized = True
                result_holder["maximized"] = True
            finally:
                self._applying_bounds = False

        self._invoke_ui(_do)
        return result_holder["maximized"]

    def _apply_restore(self, target_bounds: tuple[int, int, int, int] | None = None) -> bool:
        form = self._get_native_form()
        if form is None:
            return False
        result_holder = {"maximized": self._is_maximized}

        def _do() -> None:
            import System.Windows.Forms as WinForms
            from System.Drawing import Rectangle

            self._applying_bounds = True
            try:
                if form.WindowState != WinForms.FormWindowState.Normal:
                    form.WindowState = WinForms.FormWindowState.Normal
                bounds = target_bounds or self._normal_bounds
                if bounds is not None:
                    x, y, w, h = bounds
                    form.Bounds = Rectangle(int(x), int(y), int(w), int(h))
                self._is_maximized = False
                result_holder["maximized"] = False
            finally:
                self._applying_bounds = False

        self._invoke_ui(_do)
        return result_holder["maximized"]

    def on_window_shown(self) -> None:
        """Cache HWND/min-size on UI thread and attach WinForms Resize guard for taskbar-safe maximize."""
        if sys.platform != "win32":
            return
        form = self._get_native_form()
        if form is None:
            return

        def _cache_ui_metrics() -> None:
            handle = getattr(form, "Handle", None)
            if handle is not None:
                try:
                    self._cached_hwnd = int(handle.ToInt64())
                except Exception:
                    try:
                        self._cached_hwnd = int(handle.ToInt32())
                    except Exception:
                        pass
            min_size = getattr(form, "MinimumSize", None)
            if min_size is not None:
                try:
                    self._cached_min_size = (
                        max(480, int(min_size.Width)),
                        max(360, int(min_size.Height)),
                    )
                except Exception:
                    pass

        self._invoke_ui(_cache_ui_metrics)

        if not hasattr(form, "Resize"):
            return

        def _on_resize(_sender, _args) -> None:
            if self._applying_bounds:
                return
            try:
                import System.Windows.Forms as WinForms

                if form.WindowState == WinForms.FormWindowState.Maximized:
                    # Defer out of the Resize callback to avoid re-entrant WinForms issues.
                    def _fix() -> None:
                        if self._apply_working_area_maximize():
                            self._notify_max_state(True)

                    threading.Thread(target=_fix, daemon=True).start()
            except Exception:
                pass

        try:
            form.Resize += _on_resize
        except Exception:
            pass

    def _has_unsaved_or_busy(self) -> bool:
        with self._lock:
            return any(self._dirty_state.values())

    def set_dirty_state(self, state_dict: object) -> dict:
        if isinstance(state_dict, dict):
            with self._lock:
                for key in ("timelineDirty", "layoutDirty", "unsavedOutput", "isRendering"):
                    if key in state_dict:
                        self._dirty_state[key] = bool(state_dict[key])
        return {"ok": True}

    def on_window_closing(self) -> bool:
        """Intercept Alt+F4 / taskbar close when unsaved work or rendering is active."""
        with self._lock:
            if self._allow_close:
                return True
            should_guard = any(self._dirty_state.values())
        if not should_guard:
            return True

        win = self._window
        if win is not None and hasattr(win, "evaluate_js"):
            def _prompt() -> None:
                try:
                    win.evaluate_js("window.__gvmtctRequestClose && window.__gvmtctRequestClose()")
                except Exception:
                    pass

            # Never call evaluate_js synchronously inside WinForms FormClosing (prevents UI deadlock).
            threading.Thread(target=_prompt, daemon=True).start()
        return False

    def window_is_maximized(self) -> dict:
        return {"maximized": self._is_maximized}

    def window_minimize(self) -> dict:
        if self._window is not None and hasattr(self._window, "minimize"):
            self._window.minimize()
        return {"ok": True}

    def window_toggle_maximize(self) -> dict:
        if sys.platform != "win32" or self._get_native_form() is None:
            return {"maximized": self._is_maximized}
        if self._is_maximized:
            maximized = self._apply_restore()
        else:
            maximized = self._apply_working_area_maximize()
        self._notify_max_state(maximized)
        return {"maximized": maximized}

    def window_close(self, force: bool = False) -> dict:
        if not force and self._has_unsaved_or_busy():
            return {"closed": False, "guarded": True}
        with self._lock:
            self._allow_close = True
        if self._window is not None and hasattr(self._window, "destroy"):
            self._window.destroy()
        return {"closed": True}

    def window_start_drag(self, mouse_ratio_x: float = 0.5) -> dict:
        """120Hz Win32 native drag loop (avoids WebView2 cross-process ReleaseCapture failure)."""
        if sys.platform != "win32":
            return {"ok": False}
        hwnd = self._get_hwnd()
        if not hwnd:
            return {"ok": False}
        with self._lock:
            if self._pointer_loop_active:
                return {"ok": False}
            self._pointer_loop_active = True

        ratio = 0.5
        try:
            ratio = max(0.05, min(0.95, float(mouse_ratio_x)))
        except (TypeError, ValueError):
            pass

        def _loop() -> None:
            try:
                start_cx, start_cy = _get_cursor_pos()
                left, top, right, bottom = _get_window_rect(hwnd)
                cur_w = max(100, right - left)
                cur_h = max(100, bottom - top)
                dragged = False
                was_max = self._is_maximized
                offset_x = start_cx - left
                offset_y = start_cy - top

                while _is_primary_mouse_down():
                    cx, cy = _get_cursor_pos()
                    if not dragged:
                        if abs(cx - start_cx) < 3 and abs(cy - start_cy) < 3:
                            time.sleep(0.008)
                            continue
                        dragged = True
                        if was_max:
                            norm = self._normal_bounds
                            if norm is not None:
                                _, _, nw, nh = norm
                            else:
                                nw, nh = max(960, int(cur_w * 0.78)), max(680, int(cur_h * 0.78))
                            wa = _get_working_area_for_point(cx, cy)
                            wa_top = wa[1] if wa is not None else None
                            new_left = int(cx - nw * ratio)
                            new_top = _compute_restore_top_from_maximize(cy, wa_top)
                            self._apply_restore((new_left, new_top, nw, nh))
                            self._notify_max_state(False)
                            was_max = False
                            cur_w, cur_h = nw, nh
                            offset_x = cx - new_left
                            offset_y = cy - new_top
                    _set_window_pos_no_zorder(hwnd, cx - offset_x, cy - offset_y, cur_w, cur_h)
                    time.sleep(0.008)

                if dragged and not was_max:
                    end_cx, end_cy = _get_cursor_pos()
                    wa = _get_working_area_for_point(end_cx, end_cy)
                    if wa is not None and end_cy <= wa[1] + 4:
                        maximized = self._apply_working_area_maximize(anchor_point=(end_cx, end_cy))
                        self._notify_max_state(maximized)
            finally:
                with self._lock:
                    self._pointer_loop_active = False

        threading.Thread(target=_loop, daemon=True).start()
        return {"ok": True}

    def window_start_resize(self, edge: str) -> dict:
        """120Hz Win32 native 8-direction resize loop honoring MinimumSize."""
        if sys.platform != "win32":
            return {"ok": False}
        direction = str(edge or "").strip().lower()
        if direction not in self._VALID_EDGES:
            return {"ok": False}
        if self._is_maximized:
            return {"ok": False}
        hwnd = self._get_hwnd()
        if not hwnd:
            return {"ok": False}
        with self._lock:
            if self._pointer_loop_active:
                return {"ok": False}
            self._pointer_loop_active = True

        min_w, min_h = self._cached_min_size

        def _loop() -> None:
            try:
                start_cx, start_cy = _get_cursor_pos()
                left, top, right, bottom = _get_window_rect(hwnd)
                while _is_primary_mouse_down():
                    cx, cy = _get_cursor_pos()
                    dx = cx - start_cx
                    dy = cy - start_cy
                    new_l, new_t, new_r, new_b = left, top, right, bottom
                    if "w" in direction:
                        new_l = min(right - min_w, left + dx)
                    if "e" in direction:
                        new_r = max(left + min_w, right + dx)
                    if "n" in direction:
                        new_t = min(bottom - min_h, top + dy)
                    if "s" in direction:
                        new_b = max(top + min_h, bottom + dy)
                    _set_window_pos_no_zorder(hwnd, new_l, new_t, new_r - new_l, new_b - new_t)
                    time.sleep(0.008)
            finally:
                with self._lock:
                    self._pointer_loop_active = False

        threading.Thread(target=_loop, daemon=True).start()
        return {"ok": True}

    def pick_video_file(self) -> dict:
        """Open native video file picker and bookmark it in-place (zero copy into temp)."""
        import webview

        if self._window is None:
            return {"cancelled": True, "error": "桌面窗口未初始化。"}

        open_kind = getattr(webview, "FileDialog", None)
        dialog_type = open_kind.OPEN if open_kind is not None else webview.OPEN_DIALOG
        chosen = self._window.create_file_dialog(
            dialog_type,
            file_types=("视频文件 (*.mp4;*.mov;*.mkv;*.webm;*.avi;*.m4v)", "所有文件 (*.*)"),
        )
        video_str = _normalize_dialog_path(chosen)
        if not video_str:
            return {"cancelled": True}
        try:
            session = self._job_manager.register_external_video(Path(video_str))
            return {
                "cancelled": False,
                "video_id": session.video_id,
                "filename": session.filename,
                "width": session.info.width,
                "height": session.info.height,
                "fps": round(float(session.info.fps), 3),
                "duration_ms": session.info.duration_ms,
                "has_audio": session.info.has_audio,
                "rotation": session.info.rotation,
                "source_kind": session.source_kind,
                "stream_url": f"/api/videos/{session.video_id}/stream",
                "recent_videos": self._job_manager.list_recent_videos(),
            }
        except Exception as exc:
            return {"cancelled": False, "error": f"读取源视频失败：{exc}"}

    def pick_asset_folder(self) -> dict:
        """Open native folder picker and register the user-approved folder under a random folder_id."""
        import webview

        if self._window is None:
            return {"cancelled": True, "error": "桌面窗口未初始化。"}

        folder_kind = getattr(webview, "FileDialog", None)
        dialog_type = folder_kind.FOLDER if folder_kind is not None else webview.FOLDER_DIALOG
        chosen = self._window.create_file_dialog(dialog_type)
        folder_str = _normalize_dialog_path(chosen)
        if not folder_str:
            return {"cancelled": True}
        try:
            session = self._job_manager.register_asset_folder(Path(folder_str))
            payload = self._job_manager.scan_asset_folder(session.folder_id)
            if payload is None:
                return {"cancelled": False, "error": "无法读取所选文件夹。"}
            return {"cancelled": False, **payload}
        except Exception as exc:
            return {"cancelled": False, "error": f"导入文件夹失败：{exc}"}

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
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(record.output_path, dest)
            return {"saved": True, "path": str(dest)}
        except OSError as exc:
            return {"saved": False, "error": f"保存成品视频失败：{exc}"}

    def reset_saved_timeline_path(self) -> dict:
        """Forget the remembered quick-save timeline path when switching or clearing timelines."""
        with self._lock:
            self._last_saved_timeline_path = None
        return {"ok": True}

    def save_text_file(
        self,
        filename: str,
        lrc_content: str,
        srt_content: str | None = None,
    ) -> dict:
        import webview

        if self._window is None:
            return {"saved": False, "error": "桌面窗口未初始化。"}

        safe_name = Path(filename).name or "timeline.lrc"
        ext = Path(safe_name).suffix.lower()
        file_types = (
            ("SRT 字幕时间轴 (*.srt)", "LRC 单时间戳文件 (*.lrc)", "所有文件 (*.*)")
            if ext == ".srt"
            else ("LRC 单时间戳文件 (*.lrc)", "SRT 字幕时间轴 (*.srt)", "所有文件 (*.*)")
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
        if not dest.suffix:
            dest = dest.with_suffix(ext if ext in (".lrc", ".srt") else ".lrc")
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            content = _choose_timeline_content(dest, lrc_content, srt_content)
            dest.write_text(content, encoding="utf-8")
        except OSError as exc:
            return {"saved": False, "error": f"保存时间轴失败：{exc}"}
        with self._lock:
            self._last_saved_timeline_path = dest
        return {"saved": True, "path": str(dest), "format": dest.suffix.lower().lstrip(".")}

    def save_text_to_saved_path(
        self,
        lrc_content: str,
        srt_content: str | None = None,
    ) -> dict:
        """Silently overwrite the exact timeline file previously chosen via save_text_file."""
        with self._lock:
            dest = self._last_saved_timeline_path
        if dest is None:
            return {"saved": False, "needs_dialog": True}
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            content = _choose_timeline_content(dest, lrc_content, srt_content)
            dest.write_text(content, encoding="utf-8")
            return {"saved": True, "path": str(dest), "format": dest.suffix.lower().lstrip(".")}
        except OSError as exc:
            return {"saved": False, "error": f"保存失败：{exc}"}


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
    """Launch native frameless pywebview window. Returns False if pywebview/GUI cannot start.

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
            frameless=True,
            easy_drag=False,
            background_color="#17191e",
            text_select=True,
        )
        api.bind_window(window)
        events = getattr(window, "events", None)
        if events is not None:
            if hasattr(events, "closing"):
                events.closing += api.on_window_closing
            if hasattr(events, "shown"):
                events.shown += api.on_window_shown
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

        print("=" * 60)
        print("  GVMTCT — 通用视频素材贴图合成工具")
        print(f"  访问地址: {url}")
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
        browser_shutdown_enabled = {"enabled": args.mode == "browser" and not args.headless}
        server_holder: dict[str, uvicorn.Server | None] = {"server": None}

        def _request_server_shutdown() -> None:
            terminate_active_ffmpeg_processes()
            active_server = server_holder["server"]
            if active_server is not None:
                active_server.should_exit = True

        fastapi_app = create_app(
            job_manager=job_manager,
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
