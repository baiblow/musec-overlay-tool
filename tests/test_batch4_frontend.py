"""Verification tests for Spec 004 Batch 4 + Spec 006 UI-3 frontend contracts."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

from fastapi.testclient import TestClient

from app.jobs import JobManager
from app.main import create_app
from app.runtime import get_web_dir


def test_b4_and_ui3_frontend_contracts(tmp_path: Path) -> None:
    """Verify UI-3 removes packs, adds frameless/folder/dirty/undo controls, and preserves safety contracts."""
    web_dir = get_web_dir()
    html = (web_dir / "index.html").read_text(encoding="utf-8")
    css = (web_dir / "style.css").read_text(encoding="utf-8")
    js = (web_dir / "app.js").read_text(encoding="utf-8")

    # Old packs UI must be completely removed
    for forbidden in ('id="packSelect"', 'id="assetSourceTabs"', "素材包", "临时图片", "/api/packs"):
        assert forbidden not in html, f"Forbidden legacy pack marker in index.html: {forbidden}"
        assert forbidden not in js, f"Forbidden legacy pack marker in app.js: {forbidden}"

    # New UI-3 HTML markers
    for required in (
        'id="windowControls"',
        'id="windowResizeGrips"',
        'id="refreshAssetsBtn"',
        'id="importFolderBtn"',
        'id="addAssetsBtn"',
        'id="assetGrid"',
        'id="compactRenderBtn"',
        'id="unsavedCloseDialog"',
        'id="shutdownBtn"',
        'id="resetPosBtn"',
        'id="importedFileHint"',
        'data-mode="file">导入文件',
        'data-mode="tap">手动打轴',
    ):
        assert required in html, f"Missing UI-3 marker in index.html: {required}"

    # CSS contracts
    assert ".sticker-box.hud-inside .sticker-hud" in css
    assert ".end-cell" in css
    assert ".win-controls" in css
    assert ".win-resize-grips" in css
    assert ".asset-remove-btn" in css
    assert ".pack-bar" not in css

    # Preserved JS contracts + new UI-3 contracts
    assert "if (e.repeat) return;" in js
    assert 'preserve_clear_points", "1"' in js
    assert "for (let i = resolved.length - 1; i >= 0; i--)" in js
    assert "new AbortController()" in js
    assert '"video_session_expired"' in js
    assert '"asset_folder_expired"' in js
    assert "FFMPEG_SOURCE_LABELS" in js
    assert '"/api/shutdown"' in js
    assert "tr.innerHTML =" not in js
    assert "submitUploadSeq !== state.videoUploadSeq" in js
    assert 'active.tagName === "BUTTON"' in js
    assert "结束时间必须大于开始时间" in js
    assert "invalidateTimelineCache" in js
    assert "undoTimelineEdit" in js
    assert "save_text_to_saved_path" in js
    assert "__gvmtctRequestClose" in js
    assert "showDirectoryPicker" in js
    assert "showSaveFilePicker" in js
    assert "loadRecentVideos" in js
    assert "pick_video_file" in js
    assert "recentVideosDrawer" in html
    assert "recentVideosSubmenu" in html
    for top_menu in ("文件(F)", "编辑(E)", "剪辑(C)", "音频(A)", "视图(V)", "帮助(H)"):
        assert top_menu in html, f"Missing pro mnemonic menu label in index.html: {top_menu}"
    assert 'id="studioTooltip"' in html
    assert "setupStudioTooltips" in js
    assert "#0078d7" not in css

    node = shutil.which("node")
    if node:
        for script_name in ("timeline-core.js", "app.js"):
            res = subprocess.run([node, "--check", str(web_dir / script_name)], capture_output=True, text=True)
            assert res.returncode == 0, f"JS syntax error in {script_name}: {res.stderr}"
        js_test = web_dir.parent / "tests" / "js" / "timeline_core.test.js"
        res_test = subprocess.run([node, "--test", str(js_test)], capture_output=True, text=True)
        assert res_test.returncode == 0, f"JS unit tests failed:\n{res_test.stdout}\n{res_test.stderr}"

    jm = JobManager(work_root=tmp_path / "w")
    client = TestClient(create_app(job_manager=jm))
    assert client.get("/").status_code == 200
    assert client.get("/static/timeline-core.js").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/logo.png").status_code == 200
    jm.shutdown()
