"""Build a self-contained Windows desktop executable folder for GVMTCT.

Usage (from project root):
    .venv\\Scripts\\python.exe packaging\\build_portable.py

Output:
    dist/GVMTCT/
      ├─ GVMTCT.exe                  (double-click to open native desktop app window, no black console)
      ├─ 使用手册.md                   (full user manual in Markdown)
      ├─ 使用说明.txt                  (quick-start plain-text guide for Windows Notepad)
      ├─ LICENSE                     (GVMTCT Noncommercial + No-Claude license)
      ├─ THIRD_PARTY_NOTICES.md      (third-party license attribution)
      ├─ 使用浏览器模式启动.bat          (optional fallback launcher opening in Chrome/Edge)
      ├─ bin/ffmpeg.exe
      ├─ bin/ffprobe.exe
      ├─ bin/FFMPEG_LICENSE.txt
      └─ _internal/...
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "GVMTCT"


def _ensure_icon(project_root: Path) -> Path:
    packaging_dir = str(project_root / "packaging")
    if packaging_dir not in sys.path:
        sys.path.insert(0, packaging_dir)
    from generate_icon import generate_icons

    _logo_png, ico_path = generate_icons(project_root)
    return ico_path


def main() -> int:
    project_root = Path(__file__).resolve().parent.parent
    run_entry = project_root / "run.py"
    web_dir = project_root / "web"
    bin_dir = project_root / "bin"

    ffmpeg_exe = bin_dir / "ffmpeg.exe"
    ffprobe_exe = bin_dir / "ffprobe.exe"
    if not ffmpeg_exe.is_file() or not ffprobe_exe.is_file():
        print("错误：缺少项目本地 bin/ffmpeg.exe 或 bin/ffprobe.exe，无法打包可执行程序。")
        return 1

    icon_path = _ensure_icon(project_root)

    # Remove legacy MusecOverlayDemo output directory if present so old builds do not pile up.
    legacy_dist = project_root / "dist" / "MusecOverlayDemo"
    if legacy_dist.exists():
        shutil.rmtree(legacy_dist, ignore_errors=True)

    dist_app_dir = project_root / "dist" / APP_NAME
    backup_dir = project_root / "dist" / f"{APP_NAME}._backup"
    moved_backup = False

    # Atomic pre-flight lock check: rename existing dist/GVMTCT before PyInstaller deletes anything.
    if dist_app_dir.exists():
        if backup_dir.exists():
            try:
                shutil.rmtree(backup_dir)
            except OSError as exc:
                print(
                    f"错误：无法清理上次的临时备份目录 {backup_dir}（{exc}），"
                    "请确认没有旧程序占着文件后再试。"
                )
                return 1
        try:
            dist_app_dir.rename(backup_dir)
            moved_backup = True
        except PermissionError:
            print(
                f"检测到 {dist_app_dir / (APP_NAME + '.exe')} 正在运行中（目录被占用）。\n"
                "本次未删除任何现有文件，请先关闭已打开的软件窗口后再重新编译。"
            )
            return 1
        except OSError as exc:
            print(
                f"无法备份现有输出目录 {dist_app_dir}（{exc}）。\n"
                "本次未删除任何现有文件，请先关闭相关窗口或资源管理器后重试。"
            )
            return 1

    build_dir = project_root / "build"
    spec_file = project_root / f"{APP_NAME}.spec"

    def _restore_backup() -> None:
        if not moved_backup or not backup_dir.exists():
            return
        if dist_app_dir.exists():
            shutil.rmtree(dist_app_dir, ignore_errors=True)
        try:
            backup_dir.rename(dist_app_dir)
            print("编译未完成，已自动将旧版程序目录完整还原。")
        except OSError as restore_exc:
            print(f"警告：自动还原旧版目录失败，备份仍保留在 {backup_dir}：{restore_exc}")

    def _cleanup_caches() -> None:
        if build_dir.exists():
            shutil.rmtree(build_dir, ignore_errors=True)
        if spec_file.is_file():
            spec_file.unlink(missing_ok=True)

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--noconsole",
        "--name",
        APP_NAME,
        "--icon",
        str(icon_path),
        "--add-data",
        f"{web_dir};web",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.lifespan.on",
        "--collect-all",
        "webview",
        "--collect-all",
        "clr_loader",
        "--collect-all",
        "pythonnet",
        "--exclude-module",
        "numpy.testing",
        "--exclude-module",
        "numpy.f2py",
        "--exclude-module",
        "numpy.tests",
        "--exclude-module",
        "pytest",
        str(run_entry),
    ]

    try:
        print("开始执行 PyInstaller 桌面可执行程序打包...")
        result = subprocess.run(cmd, cwd=project_root)
        if result.returncode != 0:
            _restore_backup()
            return result.returncode

        dist_bin_dir = dist_app_dir / "bin"
        dist_bin_dir.mkdir(parents=True, exist_ok=True)

        for filename in ("ffmpeg.exe", "ffprobe.exe", "FFMPEG_LICENSE.txt"):
            src = bin_dir / filename
            if src.is_file():
                shutil.copy2(src, dist_bin_dir / filename)

        # Optional browser-mode fallback batch launcher
        browser_bat = dist_app_dir / "使用浏览器模式启动.bat"
        browser_bat.write_text(
            "@echo off\r\n"
            "cd /d \"%~dp0\"\r\n"
            f"start \"\" \"%~dp0{APP_NAME}.exe\" --mode browser\r\n",
            encoding="gbk",
        )

        manual_src = project_root / "docs" / "USER_MANUAL.md"
        if manual_src.is_file():
            shutil.copy2(manual_src, dist_app_dir / "使用手册.md")
        for notice_name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
            notice_src = project_root / notice_name
            if notice_src.is_file():
                shutil.copy2(notice_src, dist_app_dir / notice_name)

        readme_path = dist_app_dir / "使用说明.txt"
        readme_path.write_text(
            "GVMTCT — 通用视频素材贴图合成工具（便携版）\n"
            "==========================================\n"
            "完整文档请查看同目录《使用手册.md》。\n\n"
            "一、启动\n"
            "1. 请先将压缩包完整解压到普通文件夹，勿在压缩包内直接双击运行。\n"
            "2. 保持目录结构完整，双击 GVMTCT.exe 启动（勿单独移动 .exe）。\n"
            "3. 若桌面窗口无法打开，双击「使用浏览器模式启动.bat」在浏览器运行。\n\n"
            "二、基本流程\n"
            "1. 打开视频：文件(F) → 打开源视频，或直接拖入画面（不修改原文件）。\n"
            "2. 导入素材：左栏「素材库」导入图片文件夹（文件名即编码，不区分大小写）。\n"
            "3. 剪辑与音频（可选）：视频轨显示音轨波形；S 分割、Delete 波纹删除、I/O 标记出入点，「音频」可调 0%–200% 音量、静音与 0–3s 淡入淡出。\n"
            "4. 准备时间轴：左栏「时间轴来源」选择导入文件（.srt/.lrc/.txt）、自动听音（单音乐器独奏）或手动打轴（Space 踩点 / C 清屏）。\n"
            "5. 定位导出：拖动贴图框定位置与大小，按 Ctrl+E 导出 MP4。\n\n"
            "三、常用快捷键\n"
            "- Space：播放 / 暂停（手动打轴模式下为打下一拍）\n"
            "- S / I / O / Delete：分割 / 标记入点 / 标记出点 / 波纹删除\n"
            "- Ctrl+Z：撤销   Ctrl+S：保存   Ctrl+E：导出 MP4\n"
            "- Ctrl+滚轮：缩放时间轴   Alt+F/E/C/A/V/H：顶部菜单\n",
            encoding="utf-8",
        )
    except Exception as exc:
        print(f"打包过程中出现异常：{exc}")
        _restore_backup()
        return 1
    finally:
        _cleanup_caches()

    if moved_backup and backup_dir.exists():
        shutil.rmtree(backup_dir, ignore_errors=True)

    print(f"独立桌面可执行程序打包完成：{dist_app_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
