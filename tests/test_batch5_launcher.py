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

