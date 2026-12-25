"""Verification tests for Spec 004 Batch 4 frontend contracts (B4-01 through B4-09)."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

from fastapi.testclient import TestClient

from app.jobs import JobManager
from app.main import create_app
from app.packs import PackManager
from app.runtime import get_web_dir


def test_b4_frontend_assets_served_and_contracts_present(tmp_path: Path) -> None:
    """Verify Batch 4 UI elements, CSS rules, and JS safety contracts are wired cleanly."""
    web_dir = get_web_dir()
    html = (web_dir / "index.html").read_text(encoding="utf-8")
    css = (web_dir / "style.css").read_text(encoding="utf-8")
    js = (web_dir / "app.js").read_text(encoding="utf-8")

    # HTML markers: shutdownBtn (DEC-3), resetPosBtn (B4-08), importedFileHint (DEC-1)
    assert 'id="shutdownBtn"' in html
    assert 'id="resetPosBtn"' in html
    assert 'id="importedFileHint"' in html

    # CSS markers: hud-inside flip (B4-08), end-cell editable end time (B4-06)
    assert ".sticker-box.hud-inside .sticker-hud" in css
    assert ".end-cell" in css

    # JS contracts: repeat guard (B4-01), preserve_clear_points (B4-02), reverse overlap loop (B4-03),
    # AbortController & video_session_expired retry (B4-04), dyPx resize (B4-05), cache-busting ?v= (B4-07),
    # FFMPEG_SOURCE_LABELS & /api/shutdown (B4-09)
    assert "if (e.repeat) return;" in js
    assert 'preserve_clear_points", "1"' in js
    assert "for (let i = resolved.length - 1; i >= 0; i--)" in js
    assert "new AbortController()" in js
    assert '"video_session_expired"' in js
    assert "dragState.startH + dyPx" in js
    assert "?v=${rev}" in js
    assert "FFMPEG_SOURCE_LABELS" in js
    assert '"/api/shutdown"' in js
    assert "tr.innerHTML =" not in js
    assert "submitUploadSeq !== state.videoUploadSeq" in js
    assert 'active.tagName === "BUTTON"' in js
    assert "结束时间必须大于开始时间" in js

    # If node is available on the host, run strict JS syntax check and timeline_core unit tests
    node = shutil.which("node")
    if node:
        for script_name in ("timeline-core.js", "app.js"):
            res = subprocess.run([node, "--check", str(web_dir / script_name)], capture_output=True, text=True)
            assert res.returncode == 0, f"JS syntax error in {script_name}: {res.stderr}"
        js_test = web_dir.parent / "tests" / "js" / "timeline_core.test.js"
        res_test = subprocess.run([node, "--test", str(js_test)], capture_output=True, text=True)
        assert res_test.returncode == 0, f"JS unit tests failed:\n{res_test.stdout}\n{res_test.stderr}"

    # Static assets served over HTTP cleanly
    jm = JobManager(work_root=tmp_path / "w")
    client = TestClient(create_app(job_manager=jm, pack_manager=PackManager(tmp_path / "p")))
    assert client.get("/").status_code == 200
    assert client.get("/static/timeline-core.js").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/logo.png").status_code == 200
    jm.shutdown()
