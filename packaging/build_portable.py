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
      ├─ packs/                        (drop sticker pack folders here for one-click skin switching)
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
    packs_dir = project_root / "packs"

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
        str(run_entry),
    ]

    print("开始执行 PyInstaller 桌面可执行程序打包...")
    result = subprocess.run(cmd, cwd=project_root)
    if result.returncode != 0:
        return result.returncode

    dist_app_dir = project_root / "dist" / APP_NAME
    dist_bin_dir = dist_app_dir / "bin"
    dist_bin_dir.mkdir(parents=True, exist_ok=True)

    for filename in ("ffmpeg.exe", "ffprobe.exe", "FFMPEG_LICENSE.txt"):
        src = bin_dir / filename
        if src.is_file():
            shutil.copy2(src, dist_bin_dir / filename)

    # Copy user-manageable packs/ next to the executable so recipients can drop folders straight in.
    dist_packs_dir = dist_app_dir / "packs"
    if dist_packs_dir.exists():
        shutil.rmtree(dist_packs_dir)
    if packs_dir.is_dir():
        shutil.copytree(packs_dir, dist_packs_dir)
    else:
        dist_packs_dir.mkdir(parents=True, exist_ok=True)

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
        "1. 将整个文件夹【完整保持原样】后，直接双击 GVMTCT.exe。\n"
        "2. 稍等 1-2 秒会自动弹出独立桌面软件窗口（无需安装 Python 或 FFmpeg）。\n"
        "3. 如果更习惯在 Chrome/Edge 浏览器里使用，也可以双击「使用浏览器模式启动.bat」。\n"
        "   （浏览器模式下用完后，点击顶部菜单「文件(F) → 退出本地服务(Q)」即可彻底关闭后台程序。）\n"
        "4. 请保持整个文件夹完整，不要把 .exe 单独拖到桌面上运行。\n\n"
        "二、核心使用流程\n"
        "1. 通过顶部菜单「文件(F) → 打开源视频(O)...」，或直接把源视频拖进中间画面（选好后就能播放预览，换素材包或调坐标不用重复上传）。\n"
        "2. 在左栏「素材库」标签页里可直接切换 packs 文件夹里的多套素材包，或点「+」新建包导入图片/GIF。\n"
        "   （也可以把整套贴图文件夹直接拖进本程序同级的 packs 目录里，然后点刷新按钮。）\n"
        "3. 在中间监视器画面上直接用鼠标拖动贴图框定位置、拉右下角白芯手柄调大小（坐标提示仅在拖动时出现，不挡画面）。\n"
        "   （窗口较窄时，右栏「属性与输出」会自动折叠到画面下方，点击摘要条即可展开。）\n"
        "4. 在左栏切到「时间轴来源」标签页，选择「空格打轴」或「导入文件」：\n"
        "   - 「空格打轴」模式：填好按顺序排好的编码清单后播放视频（可调 0.5x~2.0x 倍速），敲【空格键】按顺序打拍，敲【C 键】插入清屏留白，敲【退格键 Backspace】撤回上一拍；\n"
        "   - 「导入文件」模式：直接选择已有 .srt / .lrc / .txt 自动载入，此时敲【空格键】为播放 / 暂停；\n"
        "   - 底部时间轴支持「轨道 / 列表」双视图切换：轨道可缩放、点击刻度跳转、双击或按 F2 进列表精确微调，也支持导出 .lrc / .srt。\n"
        "5. 主题切换、视图缩放、环境检测、实操教程与快捷键速查均在顶部菜单「视图(V)」和「帮助(H)」中。\n"
        "6. 点右上角「开始合成视频」出片，完成后会自动弹出预览窗，点击「保存 / 下载成品 MP4」另存到任意位置。\n"
        "   想换一套贴图风格？直接在左栏「素材库」切素材包再点右上角「换包一键重新导出」即可！\n",
        encoding="utf-8",
    )

    # Clean up intermediate PyInstaller caches so the project root stays tidy.
    build_dir = project_root / "build"
    spec_file = project_root / f"{APP_NAME}.spec"
    if build_dir.exists():
        shutil.rmtree(build_dir, ignore_errors=True)
    if spec_file.is_file():
        spec_file.unlink(missing_ok=True)

    print(f"独立桌面可执行程序打包完成：{dist_app_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
