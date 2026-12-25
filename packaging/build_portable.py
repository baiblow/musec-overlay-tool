"""Build a self-contained Windows desktop executable folder for GVMTCT.

Usage (from project root):
    .venv\\Scripts\\python.exe packaging\\build_portable.py

Output:
    dist/GVMTCT/
      ├─ GVMTCT.exe                  (double-click to open native desktop app window, no black console)
      ├─ 使用浏览器模式启动.bat          (optional fallback launcher opening in Chrome/Edge)
      ├─ 使用说明.txt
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

        readme_path = dist_app_dir / "使用说明.txt"
        readme_path.write_text(
            "GVMTCT — 通用视频素材贴图合成工具（独立桌面版）\n"
            "========================================\n"
            "一、如何启动\n"
            "1. 如果收到的是压缩包（.zip / .7z），请先【完整解压】到普通文件夹，不要在压缩软件里直接双击运行；解压后将整个文件夹保持原样，直接双击 GVMTCT.exe。\n"
            "2. 稍等 1-2 秒会自动弹出独立桌面无边框软件窗口（无需安装 Python 或 FFmpeg，合成过程无黑框弹窗）。\n"
            "3. 如果更习惯在 Chrome/Edge 浏览器里使用，也可以双击「使用浏览器模式启动.bat」。\n"
            "   （浏览器模式下用完后，点击顶部菜单「文件 → 退出本地服务」即可彻底关闭后台程序。）\n"
            "4. 请保持整个文件夹完整，不要把 .exe 单独拖到桌面上运行。\n\n"
            "二、核心使用流程\n"
            "1. 通过顶部菜单「文件 → 打开源视频…」，或直接把源视频拖进中间画面（选好后就能播放预览，换素材文件夹或调坐标不用重复上传；打开过的视频会自动记在左栏底部「历史视频」抽屉与「文件 → 最近打开的视频」中，点一下即可秒开，绝不删除你的原文件）。\n"
            "2. 在左栏「图片素材」标题栏右侧：\n"
            "   - 点【文件夹图标】：选择电脑上任意一个图片文件夹（含子文件夹），自动识别全部 PNG/JPG/JPEG/WebP/GIF；\n"
            "   - 点【刷新图标】：文件夹内增删改图片后一键重新同步；\n"
            "   - 点【＋图标】或直接拖入图片：在当前素材基础上追加或替换同名编码图片。\n"
            "   （把鼠标悬停在缩略图右上角点 × 可单张排除；点击缩略图可在画面中预览。）\n"
            "3. 在中间监视器画面上直接用鼠标拖动贴图框定位置、拉右下角白芯手柄调大小（坐标提示仅在拖动时出现，不挡画面）。\n"
            "   （窗口较窄时，右栏会自动折叠到画面下方，摘要横条右侧仍常驻「开始合成」按钮。）\n"
            "4. 左栏「时间轴来源」默认处于「导入文件」模式：\n"
            "   - 直接导入已有 .srt / .lrc / .txt 自动载入轨道，按【空格键】为正常播放 / 暂停；\n"
            "   - 若自动标注漏标或需要临时踩点，可切换到「手动打轴」模式，展开底部打拍控制条后按【空格键】记录时间点；\n"
            "   - 底部时间轴支持「轨道 / 列表」双视图切换、缩放与双击/F2 精确微调。\n"
            "5. 常用快捷键：Ctrl+S 保存时间轴与排版、Ctrl+Shift+S 另存为、Ctrl+E 开始合成导出 MP4、Ctrl+Z 撤销时间轴修改。\n"
            "   （提示：导出 .lrc 会自动附带贴图位置与缩放信息，跨电脑换设备时推荐使用 .lrc；导出 .srt 保持通用标准字幕格式。）\n"
            "   若存在未保存修改、未另存成品或正在合成，退出时会弹出保存确认提醒，防止误丢数据。\n"
            "6. 点击右栏「开始合成视频」出片（或按 Ctrl+E），完成后会自动弹出预览窗，点击「保存 / 下载成品 MP4」另存到任意位置。\n"
            "   想换一套贴图？点左栏文件夹图标改选另一文件夹再点「重新合成导出 MP4」即可！\n",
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
