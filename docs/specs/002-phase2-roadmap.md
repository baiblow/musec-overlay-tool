# Spec 002: 二期工作流（单键空格打轴、可视化拖拽排版、多素材包换肤与桌面可执行程序）

- **状态**: Verified（全部 AC-1 ~ AC-7 已实现并实测通过）
- **关联红线**: C0, C1, C2, C3, C4, C5, C6
- **源需求文档**: `../plan/plan2.md`（第三部分）及用户最终确认

---

## 1. 目标（Goal）
在一期已验证的通用视频贴图合成主链路之上，一次性完成二期全部 3 项创作体验升级，并提供独立桌面可执行程序（`pywebview` 桌面窗口 + 浏览器自动回退）供他人免安装直接使用：
1. **单键空格打轴**：导入/输入有序纯文本编码清单，边播视频（支持多档倍速）边敲空格依次打时间戳（直接复用一期单时间戳无缝衔接与清屏留白规则），支持撤回、列表微调与 `.lrc`/`.srt` 导出。
2. **可视化拖拽定位与缩放**：在源视频预览画面上直接拖动参考框定位 `(X, Y)`、拖拽缩放手柄等比调整大小，实时换算为源视频真实像素，与表单参数双向同步。
3. **多套素材包一键切换“换肤”**：按本地文件夹 `packs/<pack_name>/` 管理多套素材包（并保留临时上传模式），切换包后即时预览缺失编码、实时替换画布贴纸预览，并基于已缓存源视频一键换包重新导出，无需重复上传大视频。
4. **可执行桌面程序打包**：基于 PyInstaller + `pywebview` 打包出无黑框（或可切换浏览器模式）的 Windows 独立可执行目录，内置 `ffmpeg`/`ffprobe`、`web/` 与 `packs/`，支持原生存盘对话框。

## 2. 非目标（Non-Goals，严格遵守 C0）
- **不做** MIDI 解析、听音识谱或自动和弦识别。
- **不硬编码**任何具体乐器名称或乐器专属按钮，保持纯“编码 ↔ 文件名”通用映射。
- **不绑定**特定测试占位图片（如清屏斧）。

## 3. 核心架构与接口契约（Contracts）

### 3.1 运行时目录解析（`app/runtime.py`）
- 新增 `get_packs_dir() -> Path`：
  - 优先环境变量 `MUSEC_PACKS_DIR`；
  - 其次为可执行程序所在目录（打包态）或项目根目录（开发态）下的 `packs/` 目录（不存在时自动创建）；
  - 保证他人解压便携包后，只需把自己的素材文件夹放入 `.exe` 同级的 `packs/` 目录即可识别。
- 预留 `open_in_file_explorer(path: Path)`（仅桌面端/本机使用，安全打开 `packs/` 方便用户拖入文件夹）。

### 3.2 多素材包管理（`app/packs.py`，纯 Python，禁导入 FastAPI，遵守 C6）
- `PackInfo(name: str, path: Path, asset_count: int, codes: list[str], preview_files: dict[str, str])`
- `PackManager(packs_dir: Path)`:
  - `list_packs() -> list[PackInfo]`：扫描 `packs_dir` 下所有一级子目录（跳过隐藏目录，禁止路径穿越），调用 `AssetCatalog.from_directory` 汇总每套包可用编码及映射文件名（含扩展名，保留 GIF > PNG > WebP > JPG 优先级）。
  - `get_pack_dir(pack_name: str) -> Path`：安全校验 `pack_name`（拒绝 `..`、`/`、`\`、绝对路径），返回目录。
  - `resolve_preview_file(pack_name: str, code: str) -> Path | None`：用于前端预览真实贴纸图。
  - `create_or_update_pack(pack_name: str, files: dict[str, bytes]) -> PackInfo`：允许用户直接通过界面新建/导入一个素材包目录。

### 3.3 源视频会话复用（`app/jobs.py`，纯 Python，禁导入 FastAPI，遵守 C6）
- 新增 `VideoSession(video_id: str, filename: str, path: Path, info: VideoInfo, created_at: float)`：
  - 支持先上传一次源视频获得 `video_id`（保存在 `work_root/videos/`），返回 `VideoInfo`（显示宽、高、FPS、时长、是否含音轨）。
  - 后续提交合成任务时，既支持**一期直接传 `video` 文件**（完全向后兼容），也支持传 `video_id` 复用已上传源视频——实现换肤/改坐标/微调时间轴后**零重传一键重新导出**！
  - 注意：复用 `video_id` 的任务完成后**不删除**会话源视频（由过期清理统一回收），而一次性上传的 `input_*` 仍立即回收。

### 3.4 HTTP API 扩展（`app/main.py`）
保留一期全部接口不变，新增：
- `POST /api/videos` — 上传源视频并探测元数据，返回 `{video_id, filename, width, height, fps, duration_ms, has_audio, stream_url}`
- `GET /api/videos/{video_id}/stream` — 返回已缓存源视频流（支持 Range 拖动）
- `GET /api/packs` — 列出 `packs/` 下全部素材包及编码列表、素材包根目录路径
- `POST /api/packs` — 通过网页上传多个图片新建/更新命名素材包（`pack_name` + `files`）
- `POST /api/packs/open-folder` — 尝试在系统资源管理器打开 `packs/` 文件夹（桌面本地使用）
- `GET /api/packs/{pack_name}/preview/{code}` — 返回对应贴纸原图供可视化画布和实时预览显示
- `POST /api/timeline/parse` — 解析传入的 `.srt`/`.lrc`/`.txt`（含可选 `default_end_ms`），返回标准化事件列表 `[{start_ms, end_ms, code}]` 及 `warnings`，供前端将已有时间轴导入编辑器微调
- `POST /api/jobs`（向后兼容扩展）：
  - 源视频二选一：`video`（一期直接上传）或 `video_id`（二期零重传复用）
  - 时间轴二选一：`srt` 文件或 `srt_text`（打轴器生成的标准 `.lrc`/`.srt` 文本）
  - 素材源二选一：`pack_name`（本地素材包文件夹一键切换）或 `assets`（一期临时多选上传）

### 3.5 前端工作台（`web/index.html`, `web/style.css`, `web/app.js`）
纯原生 HTML / CSS / JS，模块化清晰，分为直观的 3 个区域：
1. **顶部素材源与视频区**：
   - 选择源视频后立即可在浏览器本地 `URL.createObjectURL` 秒开预览，同时后台静默上传建立 `video_id`（并展示源视频真实分辨率与时长）。
   - 素材来源切换：**「素材包文件夹（一键换肤）」**（下拉切换 + 刷新 + 网页新建包 + 打开文件夹 + 实时缺失编码红/黄标提示）与 **「临时多选图片」**（兼容一期）。
2. **可视化画布预览 + 拖拽定位缩放区**：
   - 在 `<video>` 上叠加精确对齐视频真实显示区域的画布层（正确处理黑边 letterboxing/pillarboxing）。
   - 实时渲染当前时间点对应的真实贴纸（或首张可用贴纸作为布局参照）在可拖拽参考框内，**严格左上角对齐**。
   - 拖动参考框主体改 `(X, Y)`，拖动右下角手柄等比改大小（自动切换为 `width` 模式或同步 `scale_ratio`），与右侧精确数字输入框双向联动；同时支持归一化比例坐标预览。
   - 播放视频时，参考框内自动按当前时间轴**实时预览贴纸切换效果**！
3. **时间轴工作区（双模式无缝切换）**：
   - **模式 A：单键空格打轴（二期核心）**：
     - 纯文本输入框粘贴或 `.txt` 导入按顺序排好的编码清单（支持换行/空格/逗号分隔；支持 `-`、`空`、`CLEAR` 主动清屏）。
     - 播放控制条：播放/暂停、倍速选择（`0.5x / 0.75x / 1.0x / 1.25x / 1.5x / 2.0x`）、快退/快进 `2s`、大号提示牌显示「上一拍 → **当前待打编码** → 下一拍」。
     - 快捷键（打轴激活时，输入框失焦下生效）：
       - `Space`：按当前视频播放时间记录队列中下一个编码（若该编码为 `-`/`空`/`CLEAR` 则记为空清屏点），并自动推进队列。
       - `C`：随时插入一个“清屏留白”时间点（不消耗编码清单里的下一项）。
       - `Backspace` / `Ctrl+Z`：撤回上一拍（同步回退编码指针，并可选跳回上一拍前 1 秒重打）。
     - 可编辑时间表：列表实时显示每条 `(开始时间, 结束时间[自动衔接], 编码)`，支持点击跳转、直接改时间/编码、插入清屏、删除行、清空重打、**一键导出 `.lrc` / `.srt`**。
   - **模式 B：直接上传已有 `.srt` / `.lrc` / `.txt`（一期模式）**：
     - 保留完整一期体验，并提供「导入到上方列表微调」按钮，一键载入时间表编辑。
4. **导出与结果区**：
   - 支持直接合成与「换包重新导出」（自动复用 `video_id`）。
   - 结果预览 `<video>` + 下载按钮（在 `pywebview` 桌面窗口中调用原生「另存为」对话框，在普通浏览器中直接触发下载）。

### 3.6 可执行桌面程序与打包（`run.py` + `packaging/build_portable.py`）
- `run.py` 支持三种运行模式：
  - 默认（`--mode auto`）：在本地启动空闲端口 FastAPI 服务，待 `/api/health` 就绪后，优先用 `pywebview` 打开独立桌面窗口（`1280×860`，标题「通用视频素材贴图合成工具」），注入 `DesktopApi`（提供原生「另存为」保存成品 MP4、`导出 .lrc/.srt` 对话框和「打开素材包文件夹」）；若环境不支持 WebView2 或加了 `--mode browser`，自动平滑回退到系统浏览器打开；加 `--no-window`（或 `--no-browser`）用于无头后台服务/测试。
  - 修复 PyInstaller `--noconsole` 下 `stdout/stderr is None` 导致 `uvicorn` 崩溃的问题（重定向日志至 `%TEMP%\musec_overlay_demo\app.log` 并在致命异常时弹 Windows 提示框）。
- `packaging/build_portable.py`：
  - PyInstaller `--onedir --noconsole` 打出 `dist/MusecOverlayDemo/`（内含 `MusecOverlayDemo.exe`、`bin/ffmpeg.exe`、`bin/ffprobe.exe`、`bin/FFMPEG_LICENSE.txt`、`packs/示例贴纸包/`、`_internal/web/` 及中文 `使用说明.txt`），开箱自带 2 套极简中性示例包（纯几何色块/动图，不含梗图），方便他人双击即可体验一键换肤！

## 4. 验收标准（Acceptance Criteria）
- [x] **AC-1（素材包扫描与换肤 API）**：`GET /api/packs` 正确列出 `packs/` 下素材包及编码，严格防路径穿越；`GET /api/packs/{pack}/preview/{code}` 返回对应图片；支持 `POST /api/packs` 新建包。
- [x] **AC-2（视频会话复用与零重传换包导出）**：`POST /api/videos` 上传源视频一次返回 `video_id` 与元数据；连续两次 `POST /api/jobs` 传入同一 `video_id` + 不同 `pack_name` 均成功渲染出不同贴图内容的 MP4，且不误删会话源视频。
- [x] **AC-3（时间轴解析 API 与空格打轴闭环）**：前端支持输入有序编码清单、调节倍速、单键 `Space` 顺序打时间戳、`C` 键插清屏、`Backspace` 撤回、表格微调、导出 `.lrc`/`.srt` 并直连合成。
- [x] **AC-4（可视化画布拖拽定位与等比缩放）**：前端在 `<video>` 上精确叠加参考框（正确换算黑边和源视频像素），拖动移动 `(X, Y)` 与拖手柄缩放均与表单双向同步，且导出成品像素位置与预览一致。
- [x] **AC-5（向后兼容与核心解耦）**：一期全部 16 项自动化测试继续 100% 通过；`app/packs.py` 等核心模块严禁导入 `fastapi`/`starlette`。
- [x] **AC-6（独立可执行程序打包与冒烟）**：`packaging/build_portable.py` 成功打出含内置 FFmpeg、Web 页面与 `packs/` 的无黑框独立可执行目录，在脱离源码目录的环境可独立运行并通过 API 与打包健康检查。
- [x] **AC-7（中文文档沉淀）**：完成后在 `../plan/` 下生成中文命名的开发完成记录文档。
