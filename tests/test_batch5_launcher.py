"""Regression tests for Spec 004 Batch 5 + Spec 006 DesktopApi close guard and silent overwrite."""

from __future__ import annotations

from pathlib import Path
import sys
import threading
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.jobs import JobManager
from app.main import create_app
import run as run_mod


def test_b5_01_desktop_init_failure_does_not_kill_local_server() -> None:
    """B5-01: when webview create_window/start fails, server.should_exit must remain False for browser fallback."""
    server1 = SimpleNamespace(should_exit=False)
    bad_wv1 = SimpleNamespace(
        settings={},
        create_window=lambda **kw: (_ for _ in ()).throw(RuntimeError("No WebView2")),
        start=lambda: None,
    )
    with patch.dict(sys.modules, {"webview": bad_wv1}):
        assert run_mod._run_desktop_window("http://127.0.0.1:8000", server1, None) is False  # type: ignore[arg-type]
    assert server1.should_exit is False

    server2 = SimpleNamespace(should_exit=False)
    bad_wv2 = SimpleNamespace(
        settings={},
        create_window=lambda **kw: object(),
        start=lambda: (_ for _ in ()).throw(RuntimeError("GUI init failed")),
    )
    with patch.dict(sys.modules, {"webview": bad_wv2}):
        assert run_mod._run_desktop_window("http://127.0.0.1:8000", server2, None) is False  # type: ignore[arg-type]
    assert server2.should_exit is False

    server3 = SimpleNamespace(should_exit=False)
    captured_kwargs: dict = {}

    def _create(**kw):
        captured_kwargs.update(kw)
        return object()

    good_wv = SimpleNamespace(settings={}, create_window=_create, start=lambda: None)
    with patch.dict(sys.modules, {"webview": good_wv}):
        assert run_mod._run_desktop_window("http://127.0.0.1:8000", server3, None) is True  # type: ignore[arg-type]
    assert server3.should_exit is True
    assert captured_kwargs.get("frameless") is True
    assert captured_kwargs.get("easy_drag") is False
    assert captured_kwargs.get("background_color") == "#17191e"


def test_b5_02_interruptible_wait_and_browser_shutdown_wiring(tmp_path: Path) -> None:
    """B5-02: KeyboardInterrupt sets server.should_exit=True; browser shutdown endpoint stops server cleanly."""
    fake_server = SimpleNamespace(should_exit=False)

    class _FakeThread:
        def __init__(self) -> None:
            self.calls = 0

        def is_alive(self) -> bool:
            return not fake_server.should_exit

        def join(self, timeout: float | None = None) -> None:
            self.calls += 1
            if self.calls == 1:
                raise KeyboardInterrupt

    ft = _FakeThread()
    run_mod._wait_server_thread_interruptible(ft, fake_server)  # type: ignore[arg-type]
    assert fake_server.should_exit is True

    srv = SimpleNamespace(should_exit=False)
    done = threading.Event()
    enabled = {"value": False}

    def _shutdown() -> None:
        srv.should_exit = True
        done.set()

    jm = JobManager(work_root=tmp_path / "w")
    client = TestClient(
        create_app(
            job_manager=jm,
            shutdown_callback=_shutdown,
            can_shutdown=lambda: enabled["value"],
        )
    )
    assert client.get("/api/health").json()["can_shutdown"] is False
    enabled["value"] = True
    assert client.get("/api/health").json()["can_shutdown"] is True
    assert client.post("/api/shutdown").status_code == 200
    assert done.wait(timeout=2.0)
    assert srv.should_exit is True
    jm.shutdown()


def test_spec006_desktop_api_close_guard_and_safe_silent_save(tmp_path: Path) -> None:
    """Spec 006 AC-9: DesktopApi blocks close when dirty and only overwrites user-chosen saved path."""
    jm = JobManager(work_root=tmp_path / "w")
    api = run_mod.DesktopApi(jm)
    js_called = threading.Event()
    destroyed = {"count": 0}
    target_srt = tmp_path / "saved.srt"

    fake_win = SimpleNamespace(
        evaluate_js=lambda script: js_called.set() if "__gvmtctRequestClose" in script else None,
        destroy=lambda: destroyed.__setitem__("count", destroyed["count"] + 1),
        create_file_dialog=lambda *args, **kwargs: (str(target_srt),),
    )
    api.bind_window(fake_win)

    # Clean state allows close immediately
    assert api.on_window_closing() is True

    # Dirty layout blocks close and triggers JS modal asynchronously
    api.set_dirty_state({"layoutDirty": True})
    assert api.on_window_closing() is False
    assert js_called.wait(timeout=2.0)
    assert api.window_close(force=False)["closed"] is False
    assert destroyed["count"] == 0

    # Silent save before any dialog asks for dialog first
    assert api.save_text_to_saved_path("[00:00.00]A1\n", "1\n00:00:00,000 --> 00:00:01,000\nA1\n")["needs_dialog"] is True

    # First dialog save writes SRT matching chosen suffix
    fake_wv = SimpleNamespace(FileDialog=SimpleNamespace(SAVE=1, FOLDER=2))
    with patch.dict(sys.modules, {"webview": fake_wv}):
        res = api.save_text_file("timeline.lrc", "[00:00.00]A1\n", "1\n00:00:00,000 --> 00:00:01,000\nA1\n")
    assert res["saved"] is True
    assert res["format"] == "srt"
    assert "-->" in target_srt.read_text(encoding="utf-8")

    # Second quick save overwrites the remembered path silently
    res2 = api.save_text_to_saved_path("[00:00.00]B2\n", "1\n00:00:00,000 --> 00:00:02,000\nB2\n")
    assert res2["saved"] is True
    assert "B2" in target_srt.read_text(encoding="utf-8")

    # Force close succeeds
    assert api.window_close(force=True)["closed"] is True
    assert destroyed["count"] == 1
    jm.shutdown()


def test_spec007_desktop_api_pick_video_file_zero_copy(tmp_path: Path) -> None:
    """Spec 007 AC-2: DesktopApi.pick_video_file registers external video without copying into temp."""
    from tests.test_mvp import _make_solid_video

    src = _make_solid_video(tmp_path / "picked.mp4", width=160, height=120, fps=10, duration_sec=0.4, with_audio=False)
    jm = JobManager(work_root=tmp_path / "w")
    api = run_mod.DesktopApi(jm)
    fake_win = SimpleNamespace(create_file_dialog=lambda *a, **kw: (str(src),))
    api.bind_window(fake_win)
    fake_wv = SimpleNamespace(FileDialog=SimpleNamespace(OPEN=0, SAVE=1, FOLDER=2))

    with patch.dict(sys.modules, {"webview": fake_wv}):
        res = api.pick_video_file()

    assert res["cancelled"] is False
    assert res["source_kind"] == "external"
    assert res["filename"] == "picked.mp4"
    assert len(res["recent_videos"]) == 1
    assert list((tmp_path / "w" / "videos").iterdir()) == []
    jm.shutdown()


def test_spec009_maximized_inset_and_autohide_edges() -> None:
    """Spec 009 AC-3/AC-4: DPI frame inset and 1px auto-hide taskbar clearance per edge."""
    # 100% DPI (frame=8px), normal docked taskbar -> no extra 1px
    assert run_mod._compute_maximized_inset_rect((-8, -8, 1928, 1048), 8, 8, None) == (0, 0, 1920, 1040)
    # 175% DPI (frame=12px), bottom auto-hide taskbar (ABE_BOTTOM=3) -> bottom inset +1px
    assert run_mod._compute_maximized_inset_rect((-12, -12, 2572, 1612), 12, 12, run_mod._ABE_BOTTOM) == (
        0,
        0,
        2560,
        1599,
    )
    # Left / Top / Right auto-hide edges each inset only their corresponding edge by 1px
    assert run_mod._compute_maximized_inset_rect((-10, -10, 1930, 1090), 10, 10, run_mod._ABE_LEFT) == (
        1,
        0,
        1920,
        1080,
    )
    assert run_mod._compute_maximized_inset_rect((-10, -10, 1930, 1090), 10, 10, run_mod._ABE_TOP) == (
        0,
        1,
        1920,
        1080,
    )
    assert run_mod._compute_maximized_inset_rect((-10, -10, 1930, 1090), 10, 10, run_mod._ABE_RIGHT) == (
        0,
        0,
        1919,
        1080,
    )
    # Degenerate tiny rect never collapses to non-positive dimensions
    l, t, r, b = run_mod._compute_maximized_inset_rect((0, 0, 4, 4), 12, 12, run_mod._ABE_BOTTOM)
    assert r > l and b > t


def test_spec009_drag_restore_bounds_multi_monitor_and_negative_y() -> None:
    """Spec 009 AC-4: drag-down restore honors negative-Y upper displays and keeps topbar reachable."""
    # Upper secondary display above primary (Y in [-1080, 0))
    x, y, w, h = run_mod._compute_drag_restore_bounds(
        cursor_x=960,
        cursor_y=-900,
        ratio_x=0.5,
        normal_w=1200,
        normal_h=760,
        work_area=(0, -1080, 1920, 1080),
    )
    assert (x, y, w, h) == (360, -916, 1200, 760)

    # Cursor at very top of negative-Y display clamps cleanly to work_area top (-1080), not 0
    _, y_top, _, _ = run_mod._compute_drag_restore_bounds(
        cursor_x=500,
        cursor_y=-1075,
        ratio_x=0.25,
        normal_w=1000,
        normal_h=700,
        work_area=(0, -1080, 1920, 1080),
    )
    assert y_top == -1080

    # Cursor near bottom edge clamps top so topbar stays accessible inside work_area
    _, y_bot, _, _ = run_mod._compute_drag_restore_bounds(
        cursor_x=500,
        cursor_y=1035,
        ratio_x=0.5,
        normal_w=1000,
        normal_h=700,
        work_area=(0, 0, 1920, 1040),
    )
    assert y_bot == 1040 - 48

    # Left negative-X monitor & clamped ratio
    x_left, y_left, w_min, h_min = run_mod._compute_drag_restore_bounds(
        cursor_x=-1000,
        cursor_y=200,
        ratio_x=9.0,  # clamped to 0.95
        normal_w=200,  # floored to 480
        normal_h=100,  # floored to 360
        work_area=(-1920, 0, 1920, 1040),
    )
    assert (w_min, h_min) == (480, 360)
    assert x_left == int(round(-1000 - 480 * 0.95))
    assert y_left == 184


def test_spec009_64bit_structs_and_subclass_failure_fallback(tmp_path: Path) -> None:
    """Spec 009 AC-4: 64-bit Win32 structs have pointer width; failed SetWindowSubclass rolls back cleanly."""
    import ctypes

    ptr_size = ctypes.sizeof(ctypes.c_void_p)
    assert ctypes.sizeof(run_mod._LRESULT) == ptr_size
    assert ctypes.sizeof(run_mod._UINT_PTR) == ptr_size
    assert ctypes.sizeof(run_mod._DWORD_PTR) == ptr_size
    assert ctypes.sizeof(run_mod._NCCALCSIZE_PARAMS) >= 48 + ptr_size
    assert ctypes.sizeof(run_mod._WINDOWPLACEMENT) == 44

    jm = JobManager(work_root=tmp_path / "w")
    api = run_mod.DesktopApi(jm)
    style_writes: list[int] = []
    orig_style = 0x16000000

    class _FakeHandle:
        def ToInt64(self) -> int:
            return 0x123456

    fake_form = SimpleNamespace(
        Handle=_FakeHandle(),
        MinimumSize=SimpleNamespace(Width=960, Height=680),
    )
    api.bind_window(SimpleNamespace(native=fake_form))
    api._invoke_ui = lambda fn: fn()  # type: ignore[method-assign]

    fake_bundle = SimpleNamespace(
        get_window_long_ptr=lambda _h, _idx: orig_style,
        set_window_long_ptr=lambda _h, _idx, val: style_writes.append(int(val)) or orig_style,
        comctl32=SimpleNamespace(SetWindowSubclass=lambda *_a: 0),
        user32=SimpleNamespace(SetWindowPos=lambda *_a: 1),
    )
    with patch.object(run_mod, "_get_win32_api", return_value=fake_bundle), patch.object(
        run_mod.sys, "platform", "win32"
    ):
        api.on_window_before_show()

    # Style was written with native bits then immediately rolled back on SetWindowSubclass failure
    assert len(style_writes) == 2
    assert (style_writes[0] & run_mod._WS_NATIVE_FRAME_BITS) == run_mod._WS_NATIVE_FRAME_BITS
    assert style_writes[1] == orig_style
    assert api._native_chrome_enabled is False
    assert api._subclass_proc_ref is None
    jm.shutdown()


def test_spec009_native_controls_resize_sync_theme_and_contracts(tmp_path: Path) -> None:
    """Spec 009 AC-1/AC-2/AC-5: before_show wiring, native ShowWindow/Resize sync, theme DWM sync, readme text."""
    # 1. _run_desktop_window wires before_show, closing, shown while preserving frameless=True
    class _Hook:
        def __init__(self) -> None:
            self.handlers: list = []

        def __iadd__(self, fn):
            self.handlers.append(fn)
            return self

    events = SimpleNamespace(before_show=_Hook(), closing=_Hook(), shown=_Hook())
    server = SimpleNamespace(should_exit=False)
    fake_wv = SimpleNamespace(
        settings={},
        create_window=lambda **_kw: SimpleNamespace(events=events),
        start=lambda: None,
    )
    with patch.dict(sys.modules, {"webview": fake_wv}):
        assert run_mod._run_desktop_window("http://127.0.0.1:8000", server, None) is True  # type: ignore[arg-type]
    assert len(events.before_show.handlers) == 1
    assert len(events.closing.handlers) == 1
    assert len(events.shown.handlers) == 1

    # 2. Native minimize / toggle maximize / external Resize sync / DWM theme sync
    jm = JobManager(work_root=tmp_path / "w")
    api = run_mod.DesktopApi(jm)
    zoomed_state = {"value": False}
    shown_cmds: list[int] = []
    dwm_calls: list[tuple[int, bool]] = []
    synced_states: list[bool] = []

    class _FakeForm:
        def __init__(self) -> None:
            self.Resize = _Hook()

    fake_form = _FakeForm()
    api.bind_window(SimpleNamespace(native=fake_form))
    api._invoke_ui = lambda fn: fn()  # type: ignore[method-assign]
    api._notify_max_state = lambda flag: synced_states.append(bool(flag))  # type: ignore[method-assign]
    api._native_chrome_enabled = True
    api._cached_hwnd = 0x5555

    def _fake_show(hwnd: int, cmd: int) -> bool:
        shown_cmds.append(cmd)
        if cmd == run_mod._SW_MAXIMIZE:
            zoomed_state["value"] = True
        elif cmd == run_mod._SW_RESTORE:
            zoomed_state["value"] = False
        return True

    with patch.object(run_mod.sys, "platform", "win32"), patch.object(
        run_mod, "_is_window_zoomed", side_effect=lambda _h: zoomed_state["value"]
    ), patch.object(run_mod, "_show_window", side_effect=_fake_show), patch.object(
        run_mod, "_apply_dwm_chrome_style", side_effect=lambda h, dark, **_kw: dwm_calls.append((h, dark)) or True
    ):
        assert api.window_is_maximized() == {"maximized": False}
        assert api.window_toggle_maximize() == {"maximized": True}
        assert api.window_toggle_maximize() == {"maximized": False}
        assert api.window_minimize() == {"ok": True}
        assert shown_cmds == [run_mod._SW_MAXIMIZE, run_mod._SW_RESTORE, run_mod._SW_MINIMIZE]

        # External Win+Up / Win+Down triggers Resize -> syncs frontend without overriding WindowState
        api._attach_resize_handler(fake_form)
        assert len(fake_form.Resize.handlers) == 1
        zoomed_state["value"] = True
        fake_form.Resize.handlers[0](fake_form, None)
        zoomed_state["value"] = False
        fake_form.Resize.handlers[0](fake_form, None)
        assert synced_states[-2:] == [True, False]

        # Theme sync updates DWM dark/light state
        assert api.window_set_theme("light") == {"ok": True, "theme": "light"}
        assert api.window_set_theme("dark") == {"ok": True, "theme": "dark"}
        assert dwm_calls == [(0x5555, False), (0x5555, True)]

    # 3. Frontend & packaging contracts
    root = Path(run_mod.__file__).resolve().parent
    app_js = (root / "web" / "app.js").read_text(encoding="utf-8")
    portable_py = (root / "packaging" / "build_portable.py").read_text(encoding="utf-8")
    assert "window_set_theme" in app_js
    assert "syncDesktopWindowTheme" in app_js
    assert "完整解压" in portable_py
    jm.shutdown()

