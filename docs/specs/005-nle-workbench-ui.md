# Spec 005: 剪辑工作台 UI（四区缝合布局、可视化时间轴与整改加固）

- **状态**: Verified（AC-1/2/3/6/7/8/9/10 实测通过；AC-4/AC-5 代码落地且播放/调高实机无误，沙箱禁 eval 未采集 raw ms/探针）
- **关联红线**: C2（左上角对齐像素契约）, C5（纯原生零构建前端与容错）, C6（不改动核心后端模块）

---

## 1. 目标（Goal）

将工具前端从深色卡片表单升级为类似剪映 / DaVinci 的 `100vh` 四区 1px 缝合剪辑工作台：提供可视化横向时间轴轨道（自适应缩放、虚拟化刻度尺、缺图红框、清屏斜纹、静态首帧缩略图）、可切换左栏双 Tab、小窗口自适应折叠属性栏与单行工具条、简洁不挡脸的贴图定位框以及完整的键盘可访问性，同时把纯时间轴计算抽离为可单元测试的零构建脚本 `web/timeline-core.js`。

## 2. 非目标（Non-Goals）

- 不修改任何后端文件（`app/`、`run.py`、`packaging/`）及 HTTP 接口契约。
- 不引入任何前端框架、构建链、CDN 或第三方字体/图标库。
- 本轮不做片段边缘拖拽改时长（时长仍由列表视图精确编辑）。
- 不自动执行 PyInstaller 或源码 ZIP 打包。

## 3. 核心数据与接口契约（Contracts）

### 3.1 布局与响应式断点
- **默认视口（`>= 1180px`）**：顶部 `34px` Photoshop 风格菜单栏（`文件(F)` / `编辑(E)` / `视图(V)` / `帮助(H)` + 右侧唯一主操作按钮 `#renderBtn`）+ 三栏 + 底部可调高时间轴（160–420px，`localStorage` 键 `musec_tl_height`），1px 缝分隔，无圆角无阴影，整页不滚动。
- **品牌与图标（GVMTCT）**：程序正式命名为 `GVMTCT`；顶栏移除左侧标题/视频信息与 FFmpeg 绿点状态（收进 `帮助(H)` 与右栏输出摘要）；沿用蓝色圆角播放框 Logo 由 `packaging/generate_icon.py` 生成 `web/logo.png`（网页图标与关于窗）和 `packaging/gvmtct.ico`（嵌入 `GVMTCT.exe`）。
- **帮助功能区（PS 风格菜单）**：`帮助(H)` 采用通栏 `#0078d7` 蓝条悬停高亮、`(X)` 助记符、`...` 弹窗标识、分组分隔线、`▶` 级联子菜单及置灰不可用项；点击弹出纯 DOM `#helpDialog`（指南、实操教程、快捷键、关于 GVMTCT、素材包规范、系统信息、FFmpeg 检测、术语）。
- **中窄视口（`1100px–1179px`）**：保持三栏，底部工具条保持单行，将 `+ 加一行`、`导出 .lrc`、`导出 .srt`、`清空` 收进 `更多 ▾` 弹层。
- **紧凑视口（`< 1100px`，最低 `960×680`）**：切为两栏，`panel-right` 落到监视器下方折叠成 32px 摘要条 `#inspectorToggleBtn`，展开状态持久化 `musec_inspector_open`；底部工具条同样单行收敛。
- **左栏双 Tab（已拍板 DEC-UI-1）**：`#leftPanelTabs` 切换 `素材库`（带缺图小红点 `#assetsMissingDot`）与 `时间轴来源`（`localStorage` 键 `musec_left_tab`）。

### 3.2 纯计算模块 `web/timeline-core.js`
兼容 Node CommonJS 与浏览器全局 `window.MusecTimelineCore`，纯函数、零 DOM 依赖：
- `resolveTimeline(timeline, totalDurMs)`：按 `(startMs, id)` 升序排序并计算 `computedEndMs`。
- `getTrackTotalDurationMs(resolved, videoDurationMs)`：计算可视总时长。
- `getFitPxPerSec(totalMs, scrollClientWidth)` / `getZoomBounds(totalMs, scrollClientWidth)`：`min = Math.min(20, fit)`、`max = 400`，避免长视频缩小反向放大（B1）。
- `getEffectivePxPerSec(statePxPerSec, totalMs, scrollClientWidth)` / `computeNextZoomPxPerSec(...)`：缩回适配阈值自动归零恢复自适应。
- `pickRulerStep(pps)` / `formatRulerTime(sec, showTenths)`：档位覆盖 `0.5s` 至 `3600s+`，保障主刻度间距 ≥ `58px` 且超 1 小时显示 `h:mm:ss`（B2）。
- `computeVisibleTickRange(totalMs, pps, minorStep, scrollLeft, viewportWidth)`：仅生成可视窗口 ± 缓冲区的刻度（P1-3）。
- `mergeIntervals` / `subtractIntervals` / `computeGapIntervals(resolved, totalMs)`：先合并片段区间再求补集，保证重叠片段不画出假间隙。
- `clipColorIndex(code, paletteLen)`：FNV-1a 稳定哈希配色索引。

### 3.3 状态、交互与快捷键契约
- 全部新增可变状态收敛于 `web/app.js` 的 `state` 对象（含 `resolvedCache`、`trackLayout`、`isScrubbingSlider`、`leftTab`、`inspectorOpen`、`trackDirty`、`lastFocusedBeforeModal` 等）。
- **已拍板 DEC-UI-2**：打轴模式（`tap`）下 `Space` 打拍、`C` 清屏、`Backspace`/`Ctrl+Z` 撤回；导入文件模式（`file`）下 `Space` 切换播放/暂停（过滤输入框、`e.repeat`，并先 `blur` 普通按钮）。
- **贴图定位框 UX（DEC-UI-3）**：平时隐藏 `#stickerHud`，仅在拖拽/缩放期间显示（`.is-dragging`）；近顶 `topPx < 26` 时保留 `.sticker-box.hud-inside .sticker-hud` 并翻至框下方，避免遮挡贴图；采用双层细线框与 `8×8px` 白芯手柄（透明伪元素放大抓取热区至 `22×22px`）。播放中未悬停/未拖拽时弱化框线与手柄。
- **保留全部旧契约**：既有 DOM `id`、`data-*`、`tests/test_batch4_frontend.py`、`tests/test_phase2.py`、`tests/test_skeleton.py` 全部断言字符串，严禁 `tr.innerHTML =`，所有新增 DOM 使用 `createElement` + `textContent` / 预置 SVG 显隐切换。

## 4. 关键边界条件与异常处理（Edge Cases）

- **长视频缩放（B1/B2）**：`300s`–`7200s+` 视频在适配下均铺满视口、缩小单调不增、刻度标签不重叠。
- **播放与拖动防抖（B3 / P1-1）**：`seekSlider` 拖动期间锁住 `isScrubbingSlider` 禁止 rAF 回写；`resolvedCache` 按版本号+时长+长度缓存，每帧零重复排序；`playheadRaf` 运行时跳过 `timeupdate`；时间文本与贴图仅在值/活动片段变化时更新 DOM。
- **垂直调高零重建（P1-2）**：`tlScroll` 的 `ResizeObserver` 仅在宽度变化时调用 `scheduleTrackRender()`，拖 `#tlResizer` 不重建 `.tl-clip`。
- **GIF 静态首帧缩略图（P1-4）**：轨道片段用 `44×44` `<canvas>` 提取首帧 `stillUrl`（异常回退原图），素材库网格和监视器预览保留动画。
- **键盘与弹窗无障碍（A1–A3）**：`.tl-clip` 支持 `Tab` 聚焦、`Enter` 跳转、`F2` 切列表编辑；`#exportDialog` 打开时记录焦点、锁定弹窗内 `Tab` 循环、`Esc` 关闭后归还焦点；倍速菜单同步 `aria-expanded` / `aria-checked`。
- **像素对齐红线（C2）**：维持 `.video-stage video { object-fit: contain }`、`.sticker-preview-img { object-position: left top }`、`overlay-viewport` 禁指针、`sticker-box` `pointer-events: auto; touch-action: none`。

## 5. 验收标准（Acceptance Criteria）

- [x] **AC-1**: 5 分钟视频适配铺满；连续 5 次缩小 `pps` 单调不增；放大至 400px/s 后点适配恢复。
- [x] **AC-2**: 5 分钟视频适配与 400px/s 刻度互不重叠且刻度 DOM 有界（61–65 个）；1 小时/2 小时时长由单测覆盖。
- [x] **AC-3**: 播放中拖动 `#seekSlider` 不回跳抽搐，松手后从新位置续播。
- [~] **AC-4**: 200 条时间轴 + 5 分钟视频实机播放流畅且 `PULSE` 轨道缩略图为静态首帧 `data:image/png`、`resolvedCache` 与 rAF 跳过 `timeupdate` 已落地（沙箱禁 eval 未采集每帧 raw ms）。
- [~] **AC-5**: 拖拽 `#tlResizer` 调整高度时 160 个可见片段稳定无闪跳、`ResizeObserver` 仅宽度变化重绘已落地（沙箱禁 eval 未写节点属性探针）。
- [x] **AC-6**: 打拍、撤回、清屏、改开始/结束/编码、自动衔接、删除、加一行、清空、导入文件后双视图完全一致。
- [x] **AC-7**: `960×680` 下右栏折叠且可展开、工具条单行（38px）带 `更多 ▾` 弹层、左栏双 Tab 切换正常、整页无滚动。
- [x] **AC-8**: 键盘聚焦片段 `Enter` 跳转、`F2` 编辑；非打轴模式 `Space` 播放/暂停；弹窗焦点锁定与归还（含异步合成弹窗兜底回 `#openResultBtn`/`#renderBtn`）。
- [x] **AC-9**: 功能零回归（拖放视频、贴图拖拽/缩放与 S7 新外观、换包、新建包、导入导出 `.srt/.lrc`、合成弹窗、浏览器退出按钮、深浅主题）。
- [x] **AC-10**: `pytest` 35/35 与 `node --test tests/js/` 4/4 全绿；`web/style.css` 中 `gradient` 仅出现在棋盘格与斜纹，无装饰性 `font-weight > 600`。

## 6. 验证方式（Verification）

- 自动化：`.\.venv\Scripts\python.exe -m pytest -v` 与 `node --test tests\js\timeline_core.test.js`。
- 实机验证：在 `%TEMP%` 生成 300s 测试视频与 200 条 `.lrc`，在 `1320×860` 与 `960×680` 实机浏览器逐项执行 AC-1 至 AC-9 并截图复核。
