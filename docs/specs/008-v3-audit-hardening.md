# Spec 008: V3 重构版代码审查核实与全量稳定性加固

- **状态**: Verified（全部 AC-1 ~ AC-7 实现并通过 48/48 pytest 与 5/5 Node 单测）
- **关联红线**: C1, C2, C3, C4, C5, C6
- **来源计划单**: `../../plan/musec-bug-2-V3审查核实与全量加固修复计划.md`

---

## 1. 目标（Goal）
一次性闭环修复 V3 重构版代码审查报告确认的 4 项功能/性能问题（V3-01 ~ V3-04）及深度自查发现的 10 组隐藏缺陷（G2-01 ~ G2-10），在不破坏现有 40 项后端测试与 4 项前端单测的前提下，消除误覆写旧文件风险、大素材库 $O(N^2)$ 卡顿、持锁删盘阻塞、多屏桌面窗口失灵与特殊视频合成截断缺陷。

## 2. 非目标（Non-Goals）
- 不破坏 `.srt` 标准格式（保留 V3-05 设计取舍：`.srt` 不写私有头，跨机排版使用 `.lrc`）。
- 不引入 MIDI 解析、听音识谱或前端构建工具链（遵守 C0）。
- 不改动单条 RGBA 管道 + 单次 `overlay` 渲染架构及核心模块禁导入 FastAPI 红线（遵守 C1, C6）。

## 3. 核心数据与接口契约（Contracts）
- **`app/models.py`**（均带向后兼容默认值）：
  - `VideoInfo.video_stream_index: int | None = None`
  - `SrtParseResult.layout_meta: dict[str, int | float | str] | None = None`
  - `VideoSession`: 新增 `file_size: int | None = None`、`file_mtime_ns: int | None = None`、`content_hash: str | None = None`
  - `AssetFolderSession`: 新增 `revision: str = ""`、`cached_mapping: dict[str, Path]`、`cached_scanned: bool = False`
- **`app/assets.py`**：
  - 新增 `AssetCatalog.from_layered_sources(base_source, *, excluded_codes=None, override_source=None)` 支持零拷贝叠加层与排除集。
- **`app/srt_parser.py`**：
  - 新增 `extract_layout_meta(text)`，`parse_srt_text` / `parse_srt_bytes` 统一返回 `layout_meta`。
- **`app/jobs.py`**：
  - `resolve_asset_folder_preview` 命中 `AssetFolderSession.cached_mapping`（$O(1)$），仅未命中或文件失效时回退重扫。
  - `submit_render_job` 新增 `excluded_codes`、`override_assets_dir`、`cleanup_override_assets_after`。
  - 所有 5 处缓存/过期目录删除均在释放 `self._lock` 后执行。
  - `register_video_session` 支持按 `(filename.casefold(), content_hash)` 去重；`register_external_video` / `activate_recent_video` 校验 `(st_size, st_mtime_ns)` 变化自动重探。
- **`app/main.py`**：
  - `POST /api/jobs` 在存在 `asset_folder_id` 时零拷贝直读原文件夹并仅将额外覆盖图写入 `work_dir/override_assets`。
  - `POST /api/timeline/parse` 将 `default_end_ms <= 0` 视作 `None`，返回新增 `layout_meta`。
  - `POST /api/shutdown` 增加跨站来源校验，拒绝外部站点跨站触发关服。
- **`run.py`**：
  - `DesktopApi` 新增 `reset_saved_timeline_path()`。
  - 贴顶最大化与多屏还原改用 `Screen.FromPoint`，`_apply_working_area_maximize` 在非 Normal 态读取 `RestoreBounds`，UI 线程预缓存 `hwnd` 与 `min_size`，`save_job_output`/`save_text_file` 捕获 `OSError`。
- **`web/timeline-core.js` & `web/app.js`**：
  - 新增 `resolveEffectiveTimeline(resolved, totalMs)` 对齐后端重叠/清屏裁决；轨道绘制、`computeGapIntervals` 及 `.srt`/`.lrc` 导出统一消费有效片段。
  - 切新轴/清空同步调用 `reset_saved_timeline_path()`；浏览器模式合成仅上传时间轴引用的图片；`pollJob` 改为串行 `setTimeout` + 令牌防重入。

## 4. 关键边界条件与异常处理（Edge Cases）
- 双时间戳 `0..10s A1` + `3s` 清屏：轨道显示 `0..3s A1` 与 `3..10s` 斜纹留白；导出 `.srt` 产出 `0..3s A1`；导出 `.lrc` 产出 `[00:00.000]A1` + `[00:03.000]`。
- 前置 `attached_pic` 封面流的 MKV/MP4：`probe_video` 与 FFmpeg 滤镜显式映射正文视频流，不读封面流。
- 视频 PTS 偏移 + 音频短于视频：音频通过 `atrim` 限制上限且不启用 `-shortest`，成片保留完整视频时长。
- `ffprobe` 卡死超 30 秒或大图触发 Pillow `DecompressionBombError`：输出清晰中文报错。

## 5. 验收标准（Acceptance Criteria）
- [x] **AC-1（防误覆写）**：`DesktopApi.reset_saved_timeline_path()` 重置后，快速保存返回 `needs_dialog=True` 不再覆写旧文件；前端导入新时间轴与清空时均调用该方法。
- [x] **AC-2（零重复扫盘与零整目录拷贝）**：大目录预览连续请求同一/多编码不重复触发 `DirectoryAssetSource.list_files`；桌面素材库排除或覆盖 1 张图提交合成时，临时目录仅包含覆盖图而不拷贝原目录其他文件；浏览器模式仅上传时间轴引用的图片。
- [x] **AC-3（锁外删盘、上传去重与改动重探）**：`JobManager` 5 处删盘均不在持有 `_lock` 期间调用 `shutil.rmtree`；浏览器同名同内容重复上传复用原 `video_id` 且不残留冗余缓存目录；外部书签视频原地修改后重开/激活自动更新 `VideoInfo`。
- [x] **AC-4（渲染管线精准度与稳健性）**：前置 `attached_pic` MKV 准确探测并合成正文视频；PTS 偏移 + 短音频视频完整保留原视频时长不被腰斩；`ffprobe` 带超时参数。
- [x] **AC-5（桌面无边框多屏与还原）**：贴顶最大化不再跨线程调用 `Screen.FromControl(form)`；上置副屏负数坐标向下还原不被 `0` 截断；`Win+Up` 系统最大化保留 `RestoreBounds`；另存遇到 `OSError` 返回友好错误。
- [x] **AC-6（前后端时间轴对齐、UTF-16 排版恢复与接口防护）**：双时间戳中途插清屏/重叠在轨道、`computeGapIntervals` 和 `.srt`/`.lrc` 导出一致；UTF-16 `.lrc` 经 `/api/timeline/parse` 返回 `layout_meta`；`default_end_ms<=0` 不误丢单时间戳；`/api/shutdown` 拦截跨站 `Origin`；系统信息、拖放 `.mkv`、串行轮询与说明文案同步修齐。
- [x] **AC-7（全量收尾）**：全部既有与新增 `pytest`（48/48）与 `node --test`（5/5）通过，`aoci-musec` 对齐，`GVMTCT.exe` 重编成功并提交推送。

## 6. 验证方式（Verification）
- `.\.venv\Scripts\python.exe -m pytest -v`
- `node --check web/app.js && node --check web/timeline-core.js && node --test tests/js/timeline_core.test.js`
- `.\.venv\Scripts\python.exe packaging\build_portable.py`
