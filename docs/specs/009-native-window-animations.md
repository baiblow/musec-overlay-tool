# Spec 009: Windows 原生窗口动画、Win11 圆角分屏与窗体自查修复

- **状态**: Verified（全部 AC-1 ~ AC-5 实现，52/52 pytest、5/5 Node 单测、Windows 11 实机桌面窗口全项核验及新版 `GVMTCT.exe` 冒烟全部通过）
- **关联红线**: C6（核心解耦与对外便携打包就绪；不涉及 C0-C5 音视频渲染管道改动）
- **来源计划单**: `../../plan/musec-v4-01-原生窗口动画与窗体自查修复规划.md`

---

## 1. 目标（Goal）
在不破坏 GVMTCT 无边框一体化顶栏视觉与未保存退出拦截的前提下，为 Windows 桌面版恢复原生系统最小化/最大化/还原过渡动画、Win11 原生圆角阴影与外框主题联动，修复 `Win+Up/Down` 等外部状态变化不同步的问题，并同步补齐便携包说明的「先完整解压再运行」提示。

## 2. 非目标（Non-Goals）
- 不改动音视频合成渲染管线（`app/` 模块零修改）或接入听音识谱/视频剪辑（留待后续规划 02/03）。
- 不取消 120Hz 原生鼠标拖窗与 8 方向缩放循环（避免 WebView2 跨进程 `ReleaseCapture` 粘鼠风险）。
- 不破坏非 Windows 平台和 `SetWindowSubclass` 失败时的旧版模拟最大化降级路径。

## 3. 核心数据与接口契约（Contracts）
- **`run.py` 纯计算函数（跨平台可单测）**：
  - `_compute_maximized_inset_rect(rect: tuple[int, int, int, int], frame_x: int, frame_y: int, autohide_edge: int | None = None) -> tuple[int, int, int, int]`
    - 坐标系：Windows 屏幕物理/DPI 坐标 `(left, top, right, bottom)`；四边内缩 `(frame_x, frame_y)`，当 `autohide_edge` 为 `ABE_LEFT(0) / ABE_TOP(1) / ABE_RIGHT(2) / ABE_BOTTOM(3)` 时仅对应边额外内缩 `1px`。
  - `_compute_drag_restore_bounds(cursor_x: int, cursor_y: int, ratio_x: float, normal_w: int, normal_h: int, work_area: tuple[int, int, int, int] | None) -> tuple[int, int, int, int]`
    - 坐标系：屏幕像素 `(x, y, width, height)`；支持上置副屏负 Y 坐标，确保还原顶边不越出 `work_area.top` 且位于可视高度内。
  - 保留 `_compute_restore_top_from_maximize(cursor_y, working_area_top)` 向后兼容既有回归测试。
- **`run.py` 64 位安全 Win32 子类化与 DWM 辅助**：
  - 全部 `user32` / `comctl32` / `dwmapi` / `shell32` 函数与 `SUBCLASSPROC` 回调显式声明 64 位宽度 `argtypes/restype`（`c_ssize_t` / `c_size_t` / `wintypes.HWND`）。
  - 保持 `webview.create_window(..., frameless=True, easy_drag=False, background_color="#17191e")`（避免 WinForms `FormBorderStyle.Sizable` 还原尺寸膨胀 Bug），在 `events.before_show`（WinForms STA 线程同步触发）中补位 `WS_CAPTION | WS_THICKFRAME | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX` 并挂载 `SetWindowSubclass`。
  - 子类化处理 `WM_WINDOWPOSCHANGING`（拖出还原锁定鼠标目标矩形防 WinForms 拉回旧坐标）、`WM_NCCALCSIZE`（非最大化零非客户区，最大化按 `GetDpiForWindow` + `GetSystemMetricsForDpi(32/33/92)` + `ABM_GETAUTOHIDEBAREX` 自动隐藏边内缩）、`WM_NCACTIVATE`（非最小化时 `lParam=-1` 转交 `DefSubclassProc` 杜绝经典白色标题栏残影）、`WM_NCDESTROY`（卸载子类化）。
  - `_apply_dwm_chrome_style(hwnd: int, is_dark: bool) -> bool`：静默容错设置 `DWMWA_NCRENDERING_POLICY(2)=2`、`DWMWA_USE_IMMERSIVE_DARK_MODE(20)`、`DWMWA_WINDOW_CORNER_PREFERENCE(33)=2`、`DWMWA_BORDER_COLOR(34)`（暗 `#2e323c`→`0x003c322e`，浅 `#cbd2dc`→`0x00dcd2cb`）、`DWMWA_SYSTEMBACKDROP_TYPE(38)=1`，并在 `before_show` 解绑 `SystemEvents.UserPreferenceChanged -= form.on_system_theme_changed`。
- **`DesktopApi` 桥接契约**：
  - 新增 `on_window_before_show() -> None`
  - 新增 `window_set_theme(theme: str) -> dict` → `{"ok": True, "theme": "dark" | "light"}`
  - `window_is_maximized()`、`window_minimize()`、`window_toggle_maximize()` 在原生模式启用时直连 `IsZoomed` / `ShowWindow(SW_MINIMIZE / SW_MAXIMIZE / SW_RESTORE)`，并通过 `form.Resize` 实时比较 `IsZoomed(hwnd)` 变化后异步推送 `window.__gvmtctSyncMaxState(bool)`。
  - `window_start_drag()` 最大化拖出时通过 `GetWindowPlacement` 读取真实未最大化宽高，短暂置 `DWMWA_TRANSITIONS_FORCEDISABLED=1` + `_pending_drag_restore_rect` 完成无跳闪还原后立即恢复动画。
- **`web/app.js` 契约**：
  - `applyTheme(theme)` 与 `setupDesktopWindowChrome()`（`pywebviewready` 触发时）均调用 `window.pywebview.api.window_set_theme(theme)`，浏览器模式静默忽略。
- **`packaging/build_portable.py` 契约**：
  - 生成的 `使用说明.txt` 第一条补全「收到压缩包请先完整解压再运行，不要在压缩软件中直接双击」防踩坑提示。

## 4. 关键边界条件与异常处理（Edge Cases）
- **子类化失败或非 Windows**：安装失败时立即回滚 `GWL_STYLE` 并保留 `self._native_chrome_enabled = False`，自动降级至原有 `WorkingArea` 模拟最大化逻辑，绝不阻断窗口启动。
- **高 DPI / 老系统**：`GetDpiForWindow` 异常回退 `96`；`GetSystemMetricsForDpi` 不可用回退 `GetSystemMetrics`。
- **自动隐藏任务栏**：仅在 `rcMonitor == rcWork` 时检测自动隐藏边；优先按显示器调用 `ABM_GETAUTOHIDEBAREX`，无结果时回退 `ABM_GETSTATE & ABS_AUTOHIDE` + `ABM_GETTASKBARPOS`。
- **WinForms 还原尺寸膨胀与坐标回扯**：保持 `FormBorderStyle.None` 彻底消除 `SizeFromClientSize` 膨胀；拖出还原期间通过 `WM_WINDOWPOSCHANGING` 同步覆盖 Windows 与 WinForms 两次定位。
- **回调生命周期与未保存拦截**：`self._subclass_proc_ref` 强引用保留至实例销毁，不在 `WM_NCDESTROY` 执行栈中置 `None`；`on_window_closing` 继续异步调用 `evaluate_js` 防止 UI 线程死锁。

## 5. 验收标准（Acceptance Criteria）
- [x] **AC-1（启动零白条 & 视觉质感）**：桌面版启动零白色原生标题栏闪烁，Win11 呈现原生圆角与投影，启动与切换深浅主题时外框颜色同步更新且不被系统主题覆盖。
- [x] **AC-2（原生动画、零膨胀 & 状态同步）**：点击最小化/最大化/还原、双击顶栏、拖到顶边松手、`Win+Up/Down/Left/Right` 均触发 Windows 原生动画与分屏，反复最大化/最小化还原零尺寸膨胀，右上角图标与 `.win-resize-grips` 实时同步。
- [x] **AC-3（DPI 零裁切 & 自动隐藏任务栏）**：高 DPI 缩放下最大化，顶部 34px 菜单栏与 `×` 按钮完整可见，不遮挡普通任务栏；自动隐藏任务栏可正常唤出。
- [x] **AC-4（安全性 & 边界回归）**：64 位结构体、最大化缩边与自动隐藏边、负坐标多屏拖出还原、子类化失败回退、主题同步单测全部通过；未保存关闭拦截不死锁，销毁时干净卸载子类化。
- [x] **AC-5（文档、测试、AOCI 与编译闭环）**：`使用说明.txt` 更新完毕；全量 `pytest` 与 `node --test` 全绿；AOCI 维护对齐；最新 `dist/GVMTCT/GVMTCT.exe` 编译并冒烟验证通过。

## 6. 验证方式（Verification）
- `.\.venv\Scripts\python.exe -m pytest -v`
- `node --check web/app.js && node --test tests/js/timeline_core.test.js`
- 实机启动桌面窗口核验各项原生动画、DPI 最大化、尺寸不膨胀、主题边框与关窗卸载行为
- `.\.venv\Scripts\python.exe packaging\build_portable.py`
