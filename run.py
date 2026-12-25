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


_LRESULT = ctypes.c_ssize_t
_UINT_PTR = ctypes.c_size_t
_DWORD_PTR = ctypes.c_size_t

_WM_WINDOWPOSCHANGING = 0x0046
_WM_NCDESTROY = 0x0082
_WM_NCCALCSIZE = 0x0083
_WM_NCACTIVATE = 0x0086

_GWL_STYLE = -16
_WS_CAPTION = 0x00C00000
_WS_THICKFRAME = 0x00040000
_WS_SYSMENU = 0x00080000
_WS_MINIMIZEBOX = 0x00020000
_WS_MAXIMIZEBOX = 0x00010000
_WS_NATIVE_FRAME_BITS = (
    _WS_CAPTION | _WS_THICKFRAME | _WS_SYSMENU | _WS_MINIMIZEBOX | _WS_MAXIMIZEBOX
)

_SW_SHOWNORMAL = 1
_SW_MAXIMIZE = 3
_SW_MINIMIZE = 6
_SW_RESTORE = 9

_SWP_NOSIZE = 0x0001
_SWP_NOMOVE = 0x0002
_SWP_NOZORDER = 0x0004
_SWP_NOACTIVATE = 0x0010
_SWP_FRAMECHANGED = 0x0020

_SM_SWAPBUTTON = 23
_SM_CXSIZEFRAME = 32
_SM_CYSIZEFRAME = 33
_SM_CXPADDEDBORDER = 92

_DWMWA_NCRENDERING_POLICY = 2
_DWMNCRP_ENABLED = 2
_DWMWA_TRANSITIONS_FORCEDISABLED = 3
_DWMWA_USE_IMMERSIVE_DARK_MODE = 20
_DWMWA_WINDOW_CORNER_PREFERENCE = 33
_DWMWCP_ROUND = 2
_DWMWA_BORDER_COLOR = 34
_DWMWA_SYSTEMBACKDROP_TYPE = 38
_DWMSBT_NONE = 1

_DWM_BORDER_COLOR_DARK = 0x003C322E   # #2e323c in Win32 BGR COLORREF
_DWM_BORDER_COLOR_LIGHT = 0x00DCD2CB  # #cbd2dc in Win32 BGR COLORREF

_ABM_GETSTATE = 0x00000004
_ABM_GETTASKBARPOS = 0x00000005
_ABM_GETAUTOHIDEBAREX = 0x0000000B
_ABS_AUTOHIDE = 0x00000001
_ABE_LEFT = 0
_ABE_TOP = 1
_ABE_RIGHT = 2
_ABE_BOTTOM = 3
_MONITOR_DEFAULTTONEAREST = 2


class _NCCALCSIZE_PARAMS(ctypes.Structure):
    _fields_ = [
        ("rgrc", wintypes.RECT * 3),
        ("lppos", ctypes.c_void_p),
    ]


class _WINDOWPOS(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("hwndInsertAfter", wintypes.HWND),
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("cx", ctypes.c_int),
        ("cy", ctypes.c_int),
        ("flags", wintypes.UINT),
    ]


class _WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [
        ("length", wintypes.UINT),
        ("flags", wintypes.UINT),
        ("showCmd", wintypes.UINT),
        ("ptMinPosition", wintypes.POINT),
        ("ptMaxPosition", wintypes.POINT),
        ("rcNormalPosition", wintypes.RECT),
    ]


class _MARGINS(ctypes.Structure):
    _fields_ = [
        ("cxLeftWidth", ctypes.c_int),
        ("cxRightWidth", ctypes.c_int),
        ("cyTopHeight", ctypes.c_int),
        ("cyBottomHeight", ctypes.c_int),
    ]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


class _APPBARDATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uCallbackMessage", wintypes.UINT),
        ("uEdge", wintypes.UINT),
        ("rc", wintypes.RECT),
        ("lParam", wintypes.LPARAM),
    ]


_SUBCLASSPROC = (
    ctypes.WINFUNCTYPE(
        _LRESULT,
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
        _UINT_PTR,
        _DWORD_PTR,
    )
    if hasattr(ctypes, "WINFUNCTYPE")
    else None
)


class _Win32ApiBundle:
    """Isolated 64-bit-safe Win32 DLL bindings (never mutates shared ctypes.windll argtypes)."""

    def __init__(self) -> None:
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.comctl32 = ctypes.WinDLL("comctl32", use_last_error=True)
        self.dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        self.shell32 = ctypes.WinDLL("shell32", use_last_error=True)

        u32 = self.user32
        u32.IsZoomed.argtypes = [wintypes.HWND]
        u32.IsZoomed.restype = wintypes.BOOL
        u32.IsIconic.argtypes = [wintypes.HWND]
        u32.IsIconic.restype = wintypes.BOOL
        u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u32.ShowWindow.restype = wintypes.BOOL
        u32.SetWindowPos.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.UINT,
        ]
        u32.SetWindowPos.restype = wintypes.BOOL
        u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u32.GetWindowRect.restype = wintypes.BOOL
        u32.GetWindowPlacement.argtypes = [wintypes.HWND, ctypes.POINTER(_WINDOWPLACEMENT)]
        u32.GetWindowPlacement.restype = wintypes.BOOL
        u32.SetWindowPlacement.argtypes = [wintypes.HWND, ctypes.POINTER(_WINDOWPLACEMENT)]
        u32.SetWindowPlacement.restype = wintypes.BOOL
        u32.GetSystemMetrics.argtypes = [ctypes.c_int]
        u32.GetSystemMetrics.restype = ctypes.c_int
        u32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        u32.GetCursorPos.restype = wintypes.BOOL
        u32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        u32.GetAsyncKeyState.restype = ctypes.c_short
        u32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        u32.MonitorFromWindow.restype = wintypes.HANDLE
        u32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_MONITORINFO)]
        u32.GetMonitorInfoW.restype = wintypes.BOOL

        self.get_window_long_ptr = getattr(u32, "GetWindowLongPtrW", None) or u32.GetWindowLongW
        self.get_window_long_ptr.argtypes = [wintypes.HWND, ctypes.c_int]
        self.get_window_long_ptr.restype = ctypes.c_ssize_t

        self.set_window_long_ptr = getattr(u32, "SetWindowLongPtrW", None) or u32.SetWindowLongW
        self.set_window_long_ptr.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        self.set_window_long_ptr.restype = ctypes.c_ssize_t

        self.get_dpi_for_window = getattr(u32, "GetDpiForWindow", None)
        if self.get_dpi_for_window is not None:
            self.get_dpi_for_window.argtypes = [wintypes.HWND]
            self.get_dpi_for_window.restype = wintypes.UINT

        self.get_system_metrics_for_dpi = getattr(u32, "GetSystemMetricsForDpi", None)
        if self.get_system_metrics_for_dpi is not None:
            self.get_system_metrics_for_dpi.argtypes = [ctypes.c_int, wintypes.UINT]
            self.get_system_metrics_for_dpi.restype = ctypes.c_int

        c32 = self.comctl32
        if _SUBCLASSPROC is not None:
            c32.SetWindowSubclass.argtypes = [wintypes.HWND, _SUBCLASSPROC, _UINT_PTR, _DWORD_PTR]
            c32.SetWindowSubclass.restype = wintypes.BOOL
            c32.RemoveWindowSubclass.argtypes = [wintypes.HWND, _SUBCLASSPROC, _UINT_PTR]
            c32.RemoveWindowSubclass.restype = wintypes.BOOL
        c32.DefSubclassProc.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        c32.DefSubclassProc.restype = _LRESULT

        dwm = self.dwmapi
        dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        dwm.DwmSetWindowAttribute.restype = ctypes.c_long
        dwm.DwmExtendFrameIntoClientArea.argtypes = [wintypes.HWND, ctypes.POINTER(_MARGINS)]
        dwm.DwmExtendFrameIntoClientArea.restype = ctypes.c_long

        sh32 = self.shell32
        sh32.SHAppBarMessage.argtypes = [wintypes.DWORD, ctypes.POINTER(_APPBARDATA)]
        sh32.SHAppBarMessage.restype = _UINT_PTR


_WIN32_API_CACHE: _Win32ApiBundle | None = None


def _get_win32_api() -> _Win32ApiBundle | None:
    global _WIN32_API_CACHE
    if sys.platform != "win32":
        return None
    if _WIN32_API_CACHE is None:
        try:
            _WIN32_API_CACHE = _Win32ApiBundle()
        except Exception:
            return None
    return _WIN32_API_CACHE


def _get_cursor_pos() -> tuple[int, int]:
    pt = wintypes.POINT()
    api = _get_win32_api()
    if api is not None:
        api.user32.GetCursorPos(ctypes.byref(pt))
    else:
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return int(pt.x), int(pt.y)


def _get_window_rect(hwnd: int) -> tuple[int, int, int, int]:
    rect = wintypes.RECT()
    api = _get_win32_api()
    if api is not None:
        api.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    else:
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return int(rect.left), int(rect.top), int(rect.right), int(rect.bottom)


def _is_primary_mouse_down() -> bool:
    api = _get_win32_api()
    u32 = api.user32 if api is not None else ctypes.windll.user32
    swapped = bool(u32.GetSystemMetrics(_SM_SWAPBUTTON))
    vk = 0x02 if swapped else 0x01  # VK_RBUTTON : VK_LBUTTON
    return bool(u32.GetAsyncKeyState(vk) & 0x8000)


def _set_window_pos_no_zorder(hwnd: int, x: int, y: int, w: int, h: int) -> None:
    api = _get_win32_api()
    u32 = api.user32 if api is not None else ctypes.windll.user32
    u32.SetWindowPos(
        hwnd,
        0,
        int(x),
        int(y),
        int(w),
        int(h),
        _SWP_NOZORDER | _SWP_NOACTIVATE,
    )


def _is_window_zoomed(hwnd: int) -> bool:
    api = _get_win32_api()
    if api is None:
        return False
    try:
        return bool(api.user32.IsZoomed(hwnd))
    except Exception:
        return False


def _show_window(hwnd: int, cmd: int) -> bool:
    api = _get_win32_api()
    if api is None:
        return False
    try:
        return bool(api.user32.ShowWindow(hwnd, int(cmd)))
    except Exception:
        return False


def _get_window_normal_size(hwnd: int) -> tuple[int, int] | None:
    api = _get_win32_api()
    if api is None:
        return None
    try:
        wp = _WINDOWPLACEMENT()
        wp.length = ctypes.sizeof(_WINDOWPLACEMENT)
        if not api.user32.GetWindowPlacement(hwnd, ctypes.byref(wp)):
            return None
        w = int(wp.rcNormalPosition.right - wp.rcNormalPosition.left)
        h = int(wp.rcNormalPosition.bottom - wp.rcNormalPosition.top)
        if w > 100 and h > 100:
            return w, h
    except Exception:
        pass
    return None


def _get_window_frame_inset(hwnd: int) -> tuple[int, int]:
    """Query DPI-scaled resize frame + padded border thickness for maximized WM_NCCALCSIZE inset."""
    api = _get_win32_api()
    if api is None:
        return 8, 8
    dpi = 96
    try:
        if api.get_dpi_for_window is not None:
            detected = int(api.get_dpi_for_window(hwnd))
            if detected > 0:
                dpi = detected
    except Exception:
        dpi = 96

    try:
        if api.get_system_metrics_for_dpi is not None:
            pad = int(api.get_system_metrics_for_dpi(_SM_CXPADDEDBORDER, dpi))
            fx = int(api.get_system_metrics_for_dpi(_SM_CXSIZEFRAME, dpi)) + pad
            fy = int(api.get_system_metrics_for_dpi(_SM_CYSIZEFRAME, dpi)) + pad
            return max(0, fx), max(0, fy)
    except Exception:
        pass

    try:
        pad = int(api.user32.GetSystemMetrics(_SM_CXPADDEDBORDER))
        fx = int(api.user32.GetSystemMetrics(_SM_CXSIZEFRAME)) + pad
        fy = int(api.user32.GetSystemMetrics(_SM_CYSIZEFRAME)) + pad
        return max(0, fx), max(0, fy)
    except Exception:
        return 8, 8


def _detect_autohide_taskbar_edge(hwnd: int) -> int | None:
    """Return ABE_* edge (0..3) when hwnd's monitor has an auto-hide taskbar covering full work area."""
    api = _get_win32_api()
    if api is None:
        return None
    try:
        hmon = api.user32.MonitorFromWindow(hwnd, _MONITOR_DEFAULTTONEAREST)
        if not hmon:
            return None
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if not api.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            return None
        mon = mi.rcMonitor
        wrk = mi.rcWork
        if (
            mon.left != wrk.left
            or mon.top != wrk.top
            or mon.right != wrk.right
            or mon.bottom != wrk.bottom
        ):
            return None

        # Prefer per-monitor auto-hide taskbar detection (handles multi-monitor taskbars accurately).
        for edge in (_ABE_BOTTOM, _ABE_TOP, _ABE_LEFT, _ABE_RIGHT):
            abd = _APPBARDATA()
            abd.cbSize = ctypes.sizeof(_APPBARDATA)
            abd.uEdge = edge
            abd.rc = mon
            if api.shell32.SHAppBarMessage(_ABM_GETAUTOHIDEBAREX, ctypes.byref(abd)):
                return edge

        # Fallback for older Windows builds: global auto-hide state + primary taskbar edge.
        abd_state = _APPBARDATA()
        abd_state.cbSize = ctypes.sizeof(_APPBARDATA)
        tb_state = int(api.shell32.SHAppBarMessage(_ABM_GETSTATE, ctypes.byref(abd_state)))
        if tb_state & _ABS_AUTOHIDE:
            abd_pos = _APPBARDATA()
            abd_pos.cbSize = ctypes.sizeof(_APPBARDATA)
            if api.shell32.SHAppBarMessage(_ABM_GETTASKBARPOS, ctypes.byref(abd_pos)):
                edge = int(abd_pos.uEdge)
                if edge in (_ABE_LEFT, _ABE_TOP, _ABE_RIGHT, _ABE_BOTTOM):
                    tb = abd_pos.rc
                    intersects = (
                        tb.right > mon.left
                        and tb.left < mon.right
                        and tb.bottom > mon.top
                        and tb.top < mon.bottom
                    )
                    if intersects:
                        return edge
    except Exception:
        pass
    return None


def _compute_maximized_inset_rect(
    rect: tuple[int, int, int, int],
    frame_x: int,
    frame_y: int,
    autohide_edge: int | None = None,
) -> tuple[int, int, int, int]:
    """Inset maximized WM_NCCALCSIZE rect by DPI frame thickness plus 1px for an auto-hide taskbar edge."""
    left, top, right, bottom = (int(v) for v in rect)
    fx = max(0, int(frame_x))
    fy = max(0, int(frame_y))
    l = left + fx
    t = top + fy
    r = right - fx
    b = bottom - fy
    if autohide_edge == _ABE_LEFT:
        l += 1
    elif autohide_edge == _ABE_TOP:
        t += 1
    elif autohide_edge == _ABE_RIGHT:
        r -= 1
    elif autohide_edge == _ABE_BOTTOM:
        b -= 1
    if r <= l:
        r = l + 1
    if b <= t:
        b = t + 1
    return l, t, r, b


def _compute_drag_restore_bounds(
    cursor_x: int,
    cursor_y: int,
    ratio_x: float,
    normal_w: int,
    normal_h: int,
    work_area: tuple[int, int, int, int] | None,
) -> tuple[int, int, int, int]:
    """Compute restored window bounds under the cursor, supporting negative-Y upper displays."""
    w = max(480, int(normal_w))
    h = max(360, int(normal_h))
    try:
        ratio = max(0.05, min(0.95, float(ratio_x)))
    except (TypeError, ValueError):
        ratio = 0.5
    new_left = int(round(int(cursor_x) - w * ratio))
    wa_top = int(work_area[1]) if work_area is not None else None
    new_top = _compute_restore_top_from_maximize(cursor_y, wa_top)
    if work_area is not None:
        _wa_x, wa_y, _wa_w, wa_h = (int(v) for v in work_area)
        max_top = wa_y + max(0, wa_h - 48)
        new_top = max(wa_y, min(new_top, max_top))
    return new_left, new_top, w, h


def _set_dwm_transitions_disabled(hwnd: int, disabled: bool) -> None:
    api = _get_win32_api()
    if api is None:
        return
    try:
        val = ctypes.c_int(1 if disabled else 0)
        api.dwmapi.DwmSetWindowAttribute(
            hwnd,
            _DWMWA_TRANSITIONS_FORCEDISABLED,
            ctypes.byref(val),
            ctypes.sizeof(val),
        )
    except Exception:
        pass


def _apply_dwm_chrome_style(hwnd: int, is_dark: bool, *, extend_frame: bool = False) -> bool:
    """Apply Win11 DWM dark mode, rounded corners, and themed border color (Win10 safe)."""
    api = _get_win32_api()
    if api is None or not hwnd:
        return False
    ok = False
    if extend_frame:
        try:
            margins = _MARGINS(1, 1, 1, 1)
            api.dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
        except Exception:
            pass
    attrs = (
        (_DWMWA_NCRENDERING_POLICY, _DWMNCRP_ENABLED),
        (_DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if is_dark else 0),
        (_DWMWA_WINDOW_CORNER_PREFERENCE, _DWMWCP_ROUND),
        (_DWMWA_BORDER_COLOR, _DWM_BORDER_COLOR_DARK if is_dark else _DWM_BORDER_COLOR_LIGHT),
        (_DWMWA_SYSTEMBACKDROP_TYPE, _DWMSBT_NONE),
    )
    for attr_id, attr_val in attrs:
        try:
            cval = ctypes.c_int(attr_val)
            hr = int(api.dwmapi.DwmSetWindowAttribute(hwnd, attr_id, ctypes.byref(cval), ctypes.sizeof(cval)))
            if hr == 0:
                ok = True
        except Exception:
            pass
    return ok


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
        self._native_chrome_enabled = False
        self._is_dark_theme = True
        self._subclass_proc_ref = None
        self._subclass_id = 1001
        self._subclass_hwnd: int | None = None
        self._pending_drag_restore_rect: tuple[int, int, int, int] | None = None
        self._resize_handler_attached = False
        self._last_saved_timeline_path: Path | None = None
        self._dirty_state = {
            "timelineDirty": False,
            "layoutDirty": False,
            "editDirty": False,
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

    def _cache_form_metrics_on_ui(self, form) -> int | None:
        handle = getattr(form, "Handle", None)
        hwnd: int | None = None
        if handle is not None:
            try:
                hwnd = int(handle.ToInt64())
            except Exception:
                try:
                    hwnd = int(handle.ToInt32())
                except Exception:
                    hwnd = None
        if hwnd:
            self._cached_hwnd = hwnd
        min_size = getattr(form, "MinimumSize", None)
        if min_size is not None:
            try:
                self._cached_min_size = (
                    max(480, int(min_size.Width)),
                    max(360, int(min_size.Height)),
                )
            except Exception:
                pass
        return hwnd

    def _build_subclass_proc(self, win32_api: _Win32ApiBundle):
        assert _SUBCLASSPROC is not None

        def _proc(hwnd: int, msg: int, wparam: int, lparam: int, uid: int, _ref_data: int) -> int:
            try:
                if msg == _WM_WINDOWPOSCHANGING and self._pending_drag_restore_rect is not None and lparam:
                    pos = ctypes.cast(lparam, ctypes.POINTER(_WINDOWPOS)).contents
                    tx, ty, tw, th = self._pending_drag_restore_rect
                    if not (pos.flags & _SWP_NOMOVE):
                        pos.x = tx
                        pos.y = ty
                    if not (pos.flags & _SWP_NOSIZE):
                        pos.cx = tw
                        pos.cy = th
                elif msg == _WM_NCCALCSIZE and wparam and lparam:
                    if win32_api.user32.IsZoomed(hwnd):
                        params = ctypes.cast(lparam, ctypes.POINTER(_NCCALCSIZE_PARAMS)).contents
                        r = params.rgrc[0]
                        fx, fy = _get_window_frame_inset(hwnd)
                        edge = _detect_autohide_taskbar_edge(hwnd)
                        nl, nt, nr, nb = _compute_maximized_inset_rect(
                            (r.left, r.top, r.right, r.bottom),
                            fx,
                            fy,
                            autohide_edge=edge,
                        )
                        r.left, r.top, r.right, r.bottom = nl, nt, nr, nb
                    return 0
                elif msg == _WM_NCACTIVATE:
                    # Keep WinForms focus events & Win11 DWM border updates while suppressing
                    # classic non-client white caption repaints via lParam = -1.
                    if not win32_api.user32.IsIconic(hwnd):
                        return int(win32_api.comctl32.DefSubclassProc(hwnd, msg, wparam, -1))
                elif msg == _WM_NCDESTROY:
                    self._native_chrome_enabled = False
                    self._subclass_hwnd = None
                    if self._subclass_proc_ref is not None:
                        try:
                            win32_api.comctl32.RemoveWindowSubclass(hwnd, self._subclass_proc_ref, uid)
                        except Exception:
                            pass
            except Exception:
                pass
            return int(win32_api.comctl32.DefSubclassProc(hwnd, msg, wparam, lparam))

        return _SUBCLASSPROC(_proc)

    def _install_native_window_chrome(self, form) -> bool:
        """Enable Win32 native frame bits + zero-caption subclass on a FormBorderStyle.None window."""
        if sys.platform != "win32" or _SUBCLASSPROC is None:
            return False
        win32_api = _get_win32_api()
        if win32_api is None:
            return False
        hwnd = self._cache_form_metrics_on_ui(form)
        if not hwnd:
            return False
        if self._native_chrome_enabled and self._subclass_hwnd == hwnd:
            return True

        orig_style: int | None = None
        try:
            orig_style = int(win32_api.get_window_long_ptr(hwnd, _GWL_STYLE))
            new_style = orig_style | _WS_NATIVE_FRAME_BITS
            win32_api.set_window_long_ptr(hwnd, _GWL_STYLE, new_style)
            proc = self._build_subclass_proc(win32_api)
            installed = bool(win32_api.comctl32.SetWindowSubclass(hwnd, proc, self._subclass_id, 0))
            if not installed:
                win32_api.set_window_long_ptr(hwnd, _GWL_STYLE, orig_style)
                return False
            self._subclass_proc_ref = proc
            self._subclass_hwnd = hwnd
            self._native_chrome_enabled = True
        except Exception:
            if orig_style is not None:
                try:
                    win32_api.set_window_long_ptr(hwnd, _GWL_STYLE, orig_style)
                except Exception:
                    pass
            self._native_chrome_enabled = False
            self._subclass_hwnd = None
            return False

        # Detach pywebview's OS-theme listener so app dark/light border style isn't overwritten.
        try:
            from Microsoft.Win32 import SystemEvents

            handler = getattr(form, "on_system_theme_changed", None)
            if handler is not None:
                SystemEvents.UserPreferenceChanged -= handler
        except Exception:
            pass

        _apply_dwm_chrome_style(hwnd, self._is_dark_theme, extend_frame=True)
        try:
            win32_api.user32.SetWindowPos(
                hwnd,
                0,
                0,
                0,
                0,
                0,
                _SWP_FRAMECHANGED | _SWP_NOMOVE | _SWP_NOSIZE | _SWP_NOZORDER | _SWP_NOACTIVATE,
            )
        except Exception:
            pass
        return True

    def _attach_resize_handler(self, form) -> None:
        if self._resize_handler_attached or not hasattr(form, "Resize"):
            return

        def _on_resize(_sender, _args) -> None:
            if self._native_chrome_enabled:
                hwnd = self._cached_hwnd
                if not hwnd:
                    return
                is_max = _is_window_zoomed(hwnd)
                if is_max != self._is_maximized:
                    self._is_maximized = is_max
                    self._notify_max_state(is_max)
                return

            if self._applying_bounds:
                return
            try:
                import System.Windows.Forms as WinForms

                if form.WindowState == WinForms.FormWindowState.Maximized:
                    # Fallback mode: defer out of Resize callback to avoid re-entrant WinForms issues.
                    def _fix() -> None:
                        if self._apply_working_area_maximize():
                            self._notify_max_state(True)

                    threading.Thread(target=_fix, daemon=True).start()
            except Exception:
                pass

        try:
            form.Resize += _on_resize
            self._resize_handler_attached = True
        except Exception:
            pass

    def on_window_before_show(self) -> None:
        """Install Win32 zero-caption native chrome synchronously before browser.Show() to prevent white flash."""
        if sys.platform != "win32":
            return
        form = self._get_native_form()
        if form is None:
            return

        def _setup() -> None:
            self._install_native_window_chrome(form)
            self._attach_resize_handler(form)

        self._invoke_ui(_setup)

    def on_window_shown(self) -> None:
        """Ensure HWND/min-size cached, DWM theme applied, and Resize sync attached after window is shown."""
        if sys.platform != "win32":
            return
        form = self._get_native_form()
        if form is None:
            return

        def _finalize() -> None:
            hwnd = self._cache_form_metrics_on_ui(form)
            if self._native_chrome_enabled and hwnd:
                _apply_dwm_chrome_style(hwnd, self._is_dark_theme, extend_frame=False)
                is_max = _is_window_zoomed(hwnd)
                if is_max != self._is_maximized:
                    self._is_maximized = is_max
                    self._notify_max_state(is_max)
            self._attach_resize_handler(form)

        self._invoke_ui(_finalize)

    def window_set_theme(self, theme: str = "dark") -> dict:
        """Sync DWM dark mode and Win11 outer border color with frontend dark/light theme."""
        is_dark = str(theme or "dark").strip().lower() != "light"
        self._is_dark_theme = is_dark
        if sys.platform == "win32" and self._native_chrome_enabled:
            hwnd = self._get_hwnd()
            if hwnd:
                if self._get_native_form() is not None:
                    self._invoke_ui(lambda: _apply_dwm_chrome_style(hwnd, is_dark, extend_frame=False))
                else:
                    _apply_dwm_chrome_style(hwnd, is_dark, extend_frame=False)
        return {"ok": True, "theme": "dark" if is_dark else "light"}

    def _restore_from_maximize_for_drag(self, hwnd: int, target_bounds: tuple[int, int, int, int]) -> None:
        """Restore native maximized window directly under cursor without flash or WinForms snap-back."""
        tx, ty, tw, th = (int(v) for v in target_bounds)

        def _do() -> None:
            self._pending_drag_restore_rect = (tx, ty, tw, th)
            _set_dwm_transitions_disabled(hwnd, True)
            try:
                _show_window(hwnd, _SW_RESTORE)
                _set_window_pos_no_zorder(hwnd, tx, ty, tw, th)
                self._is_maximized = False
            finally:
                _set_dwm_transitions_disabled(hwnd, False)
                self._pending_drag_restore_rect = None

        self._invoke_ui(_do)

    def _has_unsaved_or_busy(self) -> bool:
        with self._lock:
            return any(self._dirty_state.values())

    def set_dirty_state(self, state_dict: object) -> dict:
        if isinstance(state_dict, dict):
            with self._lock:
                for key in ("timelineDirty", "layoutDirty", "editDirty", "unsavedOutput", "isRendering"):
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
        if sys.platform == "win32" and self._native_chrome_enabled:
            hwnd = self._get_hwnd()
            if hwnd:
                is_max = _is_window_zoomed(hwnd)
                self._is_maximized = is_max
                return {"maximized": is_max}
        return {"maximized": self._is_maximized}

    def window_minimize(self) -> dict:
        if sys.platform == "win32" and self._native_chrome_enabled:
            hwnd = self._get_hwnd()
            if hwnd:
                self._invoke_ui(lambda: _show_window(hwnd, _SW_MINIMIZE))
                return {"ok": True}
        if self._window is not None and hasattr(self._window, "minimize"):
            self._window.minimize()
        return {"ok": True}

    def window_toggle_maximize(self) -> dict:
        if sys.platform != "win32":
            return {"maximized": self._is_maximized}
        if self._native_chrome_enabled:
            hwnd = self._get_hwnd()
            if hwnd:
                currently_max = _is_window_zoomed(hwnd)
                cmd = _SW_RESTORE if currently_max else _SW_MAXIMIZE
                self._invoke_ui(lambda: _show_window(hwnd, cmd))
                maximized = _is_window_zoomed(hwnd)
                self._is_maximized = maximized
                self._notify_max_state(maximized)
                return {"maximized": maximized}
        if self._get_native_form() is None:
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
                native_mode = self._native_chrome_enabled
                was_max = _is_window_zoomed(hwnd) if native_mode else self._is_maximized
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
                            min_w, min_h = self._cached_min_size
                            norm_size = _get_window_normal_size(hwnd) if native_mode else None
                            if norm_size is not None:
                                nw, nh = norm_size
                            elif self._normal_bounds is not None:
                                _, _, nw, nh = self._normal_bounds
                            else:
                                nw, nh = max(min_w, int(cur_w * 0.78)), max(min_h, int(cur_h * 0.78))
                            wa = _get_working_area_for_point(cx, cy)
                            new_left, new_top, nw, nh = _compute_drag_restore_bounds(
                                cx, cy, ratio, nw, nh, wa
                            )
                            if native_mode:
                                self._restore_from_maximize_for_drag(hwnd, (new_left, new_top, nw, nh))
                            else:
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
                        if native_mode:
                            self._invoke_ui(lambda: _show_window(hwnd, _SW_MAXIMIZE))
                            maximized = _is_window_zoomed(hwnd)
                            self._is_maximized = maximized
                            self._notify_max_state(maximized)
                        else:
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
        hwnd = self._get_hwnd()
        if not hwnd:
            return {"ok": False}
        if _is_window_zoomed(hwnd) if self._native_chrome_enabled else self._is_maximized:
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
            if hasattr(events, "before_show"):
                events.before_show += api.on_window_before_show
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
