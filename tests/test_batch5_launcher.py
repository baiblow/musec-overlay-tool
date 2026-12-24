"""Regression tests for Spec 004 Batch 5 launcher & graceful shutdown (B5-01, B5-02)."""

from __future__ import annotations

from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.jobs import JobManager
from app.main import create_app
from app.packs import PackManager
import run as run_mod


def test_b5_01_desktop_init_failure_does_not_kill_local_server() -> None:
    """B5-01: when webview create_window/start fails, server.should_exit must remain False for browser fallback."""
    # Case 1: create_window raises
    server1 = SimpleNamespace(should_exit=False)
    bad_wv1 = SimpleNamespace(
        settings={},
        create_window=lambda **kw: (_ for _ in ()).throw(RuntimeError("No WebView2")),
        start=lambda: None,
    )
    with patch.dict(sys.modules, {"webview": bad_wv1}):
        assert run_mod._run_desktop_window("http://127.0.0.1:8000", server1, None) is False  # type: ignore[arg-type]
    assert server1.should_exit is False

    # Case 2: start() raises
    server2 = SimpleNamespace(should_exit=False)
    bad_wv2 = SimpleNamespace(
        settings={},
        create_window=lambda **kw: object(),
        start=lambda: (_ for _ in ()).throw(RuntimeError("GUI init failed")),
    )
    with patch.dict(sys.modules, {"webview": bad_wv2}):
        assert run_mod._run_desktop_window("http://127.0.0.1:8000", server2, None) is False  # type: ignore[arg-type]
    assert server2.should_exit is False

    # Case 3: normal open & close MUST set server.should_exit = True
    server3 = SimpleNamespace(should_exit=False)
    good_wv = SimpleNamespace(
        settings={},
        create_window=lambda **kw: object(),
        start=lambda: None,
    )
    with patch.dict(sys.modules, {"webview": good_wv}):
        assert run_mod._run_desktop_window("http://127.0.0.1:8000", server3, None) is True  # type: ignore[arg-type]
    assert server3.should_exit is True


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

    # Browser fallback dynamic toggle triggers server.should_exit via /api/shutdown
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
            pack_manager=PackManager(tmp_path / "p"),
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
