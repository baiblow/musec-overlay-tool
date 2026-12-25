"""Build a self-contained Windows desktop executable folder for GVMTCT.

Usage (from project root):
    .venv\\Scripts\\python.exe packaging\\build_portable.py

Output:
    dist/GVMTCT/
      ├─ GVMTCT.exe                  (double-click to open native desktop app window, no black console)
      ├─ 使用手册.md                   (full user manual in Markdown)
      ├─ 使用说明.txt                  (quick-start plain-text guide for Windows Notepad)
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

        readme_path = dist_app_dir / "使用说明.txt"
        readme_path.write_text(
            "GVMTCT — 通用视频素材贴图合成工具（免安装桌面便携版 · 快速上手）\n"
            "================================================================\n"
            "（更详细的图文表格版说明与常见问题解答，请查看同目录下的《使用手册.md》）\n\n"
            "一、如何启动（必看）\n"
            "1. 收到压缩包（.zip）后，请先【完整解压】到普通文件夹，不要在压缩软件窗口里直接双击运行！\n"
            "2. 解压后保持整个文件夹原样，直接双击 GVMTCT.exe 即可打开软件窗口（无需装 Python 或 FFmpeg，全程无黑框）。\n"
            "3. 请勿把 GVMTCT.exe 单独拖到桌面运行；若个别电脑窗口打不开，双击「使用浏览器模式启动.bat」即可在浏览器使用。\n\n"
            "二、5 步快速出片\n"
            "1. 打开视频：点顶部「文件 → 打开源视频…」或直接把视频拖进中间画面（不修改原视频；打开过的视频可在左栏底部「历史视频」一键秒开）。\n"
            "2. 导入贴图：在左栏「图片素材」点【文件夹图标】选整套图片文件夹（图片文件名=时间轴编码，如 A4.png / PULSE.gif，不区分大小写；点刷新可同步目录改动，点 ＋ 可追加或覆盖单张图）。\n"
            "3. 剪辑与调音（可选）：底部视频轨自带声音波形——按 S 分割、点选片段按 Delete 波纹删段（贴图自动前移对齐）、按 I / O 快速裁片头片尾；点「音频 ▾」可调 0%–200% 音量、一键静音或加 0–3 秒片头片尾淡入淡出（不加贴图也可单独导出纯剪辑 MP4）。\n"
            "4. 准备时间轴：切到左栏「时间轴来源」任选一种方式：\n"
            "   - 【导入文件】：直接载入已有 .srt / .lrc / .txt 时间轴；\n"
            "   - 【自动听音】：适合笛/箫/竖笛/口风琴/萨克斯/小提琴等单音乐器独奏，一键离线听音自动生成音符与停顿清屏点；\n"
            "   - 【手动打轴】：在左栏填好编码清单，边播视频边按【空格键】踩点，按 C 插清屏留白，按退格键撤回上一拍。\n"
            "5. 摆位置并导出：在画面上直接拖动贴图框定位置、拉右下角小白块调大小，点击右栏「开始合成视频」（或按 Ctrl+E），完成后点「保存 / 下载成品 MP4」另存即可！\n\n"
            "三、常用快捷键\n"
            "- Space（空格）：播放 / 暂停（手动打轴模式下为打下一拍）\n"
            "- S / I / O / Delete：分割片段 / 设片头入点 / 设片尾出点 / 波纹删除选中片段\n"
            "- Ctrl + Z：撤销最近一步时间轴、视频剪辑或音频修改（最多 20 步）\n"
            "- Ctrl + S / Ctrl + Shift + S：保存 / 另存时间轴（存 .lrc 会自动记住贴图坐标与缩放）\n"
            "- Ctrl + E：开始合成导出 MP4\n"
            "- Ctrl + 鼠标滚轮：放大 / 缩小时间轴轨道\n",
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
