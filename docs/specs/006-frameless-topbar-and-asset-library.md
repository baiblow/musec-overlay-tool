# Spec 006: 无边框一体化顶栏、图片素材库重构、消除合成黑框与未保存保护

- **状态**: Verified
- **关联红线**: C0（通用性）, C1（单层 RGBA 管道与单次 overlay）, C2（左上角对齐）, C3（透明与 GIF 确定性）, C5（安全匹配、优先级与容错）, C6（核心解耦与路径隔离）

---

## 1. 目标（Goal）

将 GVMTCT 升级为类似 Photoshop 的无边框深色一体化顶栏桌面工作台，彻底移除冗余的「素材包（packs）」机制并重构为直觉化的「图片素材」文件夹工作流（支持递归识图、原地刷新、追加覆盖与单张移除），彻底消除 Windows 无黑框打包版调用 `ffmpeg`/`ffprobe` 时的 CMD 闪烁黑框，将「导入文件」设为默认时间轴模式并保持底栏清爽以备后续视频剪辑扩展，同时补齐右栏/窄屏常驻合成入口、`Ctrl+S` / `Ctrl+Shift+S` / `Ctrl+E` / 全局 `Ctrl+Z` 快捷键与双端未保存退出提醒。

## 2. 非目标（Non-Goals）

- 不改动单层 RGBA `stdin` 管道 + 单次 `overlay` 的渲染滤镜架构（严守 C1）。
- 不在本轮实现视频分段剪辑、裁剪或工程文件保存格式。
- 不引入任何前端框架、打包构建链或外部 CDN。
- HTTP 接口严禁接收客户端任意拼装的磁盘绝对路径字符串。
- 收尾重编 `dist\GVMTCT\GVMTCT.exe`，不自动生成桌面源码 `.zip` 归档包。

## 3. 核心数据与接口契约（Contracts）

### 3.1 数据模型（`app/models.py`）
- 新增纯数据类 `AssetFolderSession`：
  - `folder_id: str`（12 位随机 hex）
  - `folder_name: str`
  - `root_path: Path`
  - `last_accessed: float`

### 3.2 素材扫描与优先级（`app/assets.py`）
- `DirectoryAssetSource(directory: Path, *, recursive: bool = False, max_files: int = 1000, max_depth: int = 5)`
  - 跳过以 `.` 开头隐藏目录/文件以及 `__pycache__`、`node_modules`、`__macosx`；
  - 跳过所有符号链接，校验 `resolved.is_relative_to(root_resolved)`；
  - 限制递归深度（`max_depth=5`）与图片数量上限（`max_files=1000`），超限截断并写入 `scan_warnings`；
  - 按 `(depth, rel_posix.casefold())` 确定性排序。
- 同编码冲突裁决严格遵循 **`(depth, ext_priority, rel_path)`**：外层浅目录优先于深层子目录；同层按 `gif > png > webp > jpg > jpeg`；告警信息附带相对路径，消除歧义。

### 3.3 后台会话与 HTTP 路由（`app/jobs.py`, `app/main.py`）
- **已删除**：`app/packs.py`、`packs/`、`get_packs_dir()`、`/api/packs*`、`/api/health.packs_dir`、`POST /api/jobs` 的 `pack_name`。
- **新增受控目录接口**：
  - `POST /api/asset-folders/{folder_id}/refresh` -> `{folder_id, folder_name, revision, asset_count, assets: [{code, filename, rel_path, is_gif}], warnings}`（失效返回 404）。
  - `GET /api/asset-folders/{folder_id}/preview/{code}` -> `FileResponse` + `Cache-Control: no-cache, must-revalidate`（非法编码或不存在返回 404）。
- **升级 `POST /api/jobs`**：支持 `asset_folder_id`、`excluded_codes`（JSON 数组或逗号分隔）、`assets`（多文件上传）。
  - `asset_folder_id` 失效返回 400 + `error_code: "asset_folder_expired"`（含 `X-Error-Code` 响应头）；
  - 纯文件夹（无排除、无追加上传）：零拷贝直指 `root_path`，`cleanup_assets_after=False, assets_recursive=True`；
  - 文件夹 + 排除或追加：在 `work_dir/assets/` 中先拷贝未排除胜出文件，再写入上传文件并清理同主干旧后缀；
  - `_run_job` 的 `finally` 仅当 `assets_dir.resolve().is_relative_to(work_root.resolve())` 时允许删除临时素材目录。

### 3.4 渲染隐藏控制台（`app/renderer.py`）
- 新增 `_hidden_subprocess_kwargs()`：在 `sys.platform == "win32"` 时返回 `creationflags=CREATE_NO_WINDOW` 与 `STARTUPINFO(dwFlags |= STARTF_USESHOWWINDOW, wShowWindow=SW_HIDE)`。
- 应用于 `probe_video()` 与 `render_overlay_video()` 的所有子进程调用。

### 3.5 桌面桥接与无边框窗体（`run.py`）
- `webview.create_window(..., frameless=True, easy_drag=False, background_color="#17191e", min_size=(960, 680))`。
- `DesktopApi` 对外方法：
  - `window_start_drag(mouse_ratio_x=0.5)` / `window_start_resize(edge)`：基于 Win32 `GetCursorPos` + `GetAsyncKeyState`（尊重 `SM_SWAPBUTTON`）+ `SetWindowPos` 的 120Hz 原生循环；
  - `window_minimize()` / `window_toggle_maximize()` / `window_is_maximized()`：最大化对齐 `Screen.FromControl(form).WorkingArea`（不盖任务栏），并在 `form.Resize` 中拦截外部 `WindowState.Maximized` 自动折算；
  - `pick_asset_folder()`：原生目录选择弹窗 -> `register_asset_folder` + `scan_asset_folder`；
  - `save_text_file(filename, lrc_content, srt_content=None)` / `save_text_to_saved_path(lrc_content, srt_content=None)`：仅允许静默覆写会话内用户亲手选定的路径，并按最终后缀写出 `.srt` 或 `.lrc` 内容；
  - `set_dirty_state({timelineDirty, layoutDirty, unsavedOutput, isRendering})` / `window_close(force=False)`；
  - `window.events.closing` 在存在未保存改动或正在合成时返回 `False`，并在独立后台线程异步调 `evaluate_js("window.__gvmtctRequestClose && window.__gvmtctRequestClose()")`。

### 3.6 前端交互、快捷键与未保存保护（`web/`）
- **无边框顶栏**：`34px` 纯净深色一体化，左侧 `18×18` 蓝色 Logo（无标题文字）+ `文件(F) 编辑(E) 视图(V) 帮助(H)` + 拖动空白区 + 桌面端专属 `— □ ×`；浏览器模式自动隐藏控制按钮与缩放热区（`3px` 边、`6×6px` 角，不挡右上角 `×`）。
- **合成入口**：宽屏 `#renderBtn` 常驻右栏 `#resultSection` 顶部；窄屏（`<1100px`）右栏折叠条右侧常驻同步进度的 `#compactRenderBtn`。
- **图片素材面板**：左栏标题「图片素材」+ 右侧 `🔄` / `📁` / `＋` 图标 + 状态栏（`[清空]`）+ `#assetGrid` 懒加载棋盘格缩略图墙（悬停单张 `×`、点击预览、拖放追加）。`＋` 追加层优先覆盖文件夹层并自动解除对应 `excludedCodes`。
- **时间轴默认模式**：左栏 `#timelineModeTabs` 默认激活「导入文件」（第二位「手动打轴」）；默认隐藏 `#tapControlsWrap`，`Space` 为播放/暂停。
- **快捷键与脏状态**：
  - 将渲染缓存失效函数重命名为 `invalidateTimelineCache()`，与真实未保存状态 `state.dirty = { timeline, layout, output }` 彻底解耦；
  - `Ctrl+S`（保存时间轴与排版：写 `.lrc` 附 `[gvmtct-layout:...]` 头并持久化 `musec_saved_layout`；无改动但有未另存 MP4 则保存成品；仅排版改动且空时间轴直接保存偏好放行）、`Ctrl+Shift+S`（另存为）、`Ctrl+E`（合成导出）、全局 20 步 `Ctrl+Z`（非输入框焦点撤销时间轴改动）。
- **关闭确认框**：`#unsavedCloseDialog` 三按钮（保存并退出 / 不保存直接退出或中断合成并退出 / 取消）；保存弹窗取消则中止退出。

## 4. 关键边界条件与异常处理（Edge Cases）

- WebView2 跨进程鼠标捕获：不使用失效的跨线程 `ReleaseCapture`，改用 Win32 原生 120Hz 轮询。
- 系统快捷键 `Win+↑` 最大化无边框窗口：监听 `form.Resize` 自动回退 `Normal` 并铺满 `WorkingArea`。
- 浏览器目录导入与合成一致性：前端预计算胜出文件再上传，避免子目录削平造成预览与合成错位；及时 `URL.revokeObjectURL`。
- 仅修改贴图位置 `(X, Y)` 或缩放参数后退出：弹出保存提醒，点「保存并退出」自动保存 `musec_saved_layout` 且无时间轴报错。
- `pytest` 中模拟 `window` 无 `events` 属性：`run.py` 使用 `getattr` 防护，确保 `test_b5_01` 兼容。
- `aoci` 同步与清理：移除 `code:app/packs.py`、`code:packs/使用说明.txt`。

## 5. 验收标准（Acceptance Criteria）

- [x] **AC-1**: 无边框 34px 顶栏（仅蓝标 + 菜单 + 拖动区 + 桌面端 `— □ ×`），无白边/无文字标题/无顶栏合成按钮；宽屏右栏与窄屏折叠条均可见合成按钮与进度。
- [x] **AC-2**: 顶栏平滑拖动、双击最大化不遮挡任务栏、`Win+↑` 安全最大化、四边四角可缩放且受 `min_size=(960, 680)` 保护，右上角 `×` 易点不被遮挡。
- [x] **AC-3**: 仓库无 `app/packs.py` 与 `packs/`，`GET /api/packs` 返回 404，`/api/health` 无 `packs_dir`，前端与 `dist/GVMTCT/` 无素材包残留。
- [x] **AC-4**: 左栏标题「图片素材」紧邻 `🔄 / 📁 / ＋` 三图标，缩略图墙支持懒加载、GIF 角标、点击预览、悬停单张移除与拖放导入。
- [x] **AC-5**: 文件夹递归识图遵循 `(depth, ext_priority, rel_path)`，跳过隐藏目录/软链，超限告警；`🔄` 刷新无旧缓存；`＋` 追加覆盖自动解除排除；切换文件夹免重传视频合成。
- [x] **AC-6**: `probe_video` 与 `render_overlay_video` 在 `win32` 下必传 `CREATE_NO_WINDOW` 与隐藏 `STARTUPINFO`。
- [x] **AC-7**: 全量 `pytest`、`node --test` 与 `node --check` 全部通过；`dist\GVMTCT\GVMTCT.exe` 编译更新成功且无 `packs/`、`build/`、`.spec` 与桌面 `.zip`。
- [x] **AC-8**: 首次打开默认「导入文件」模式，隐藏打拍条、`Space` 播控；切到「手动打轴」完整可用。
- [x] **AC-9**: `state.dirty` 与缓存失效解耦，时间轴/排版/未存 MP4/合成中退出弹 3 按钮确认框，保存取消不误退；`Ctrl+S` / `Ctrl+Shift+S` / `Ctrl+E` / `Ctrl+Z` 全部生效；无改动顺畅退出。
- [x] **AC-10**: `aoci-musec` 对齐（`aligned=true`）并完成 Git 提交推送。

## 6. 验证方式（Verification）

- `.\.venv\Scripts\python.exe -m pytest -q`
- `node --check web\app.js` 与 `node --test tests\js\timeline_core.test.js`
- `.\.venv\Scripts\python.exe packaging\build_portable.py` 并核验 `dist\GVMTCT\` 内容
- 启动服务与无头/实机冒烟校验 `/` 与核心接口，检查无残留进程
