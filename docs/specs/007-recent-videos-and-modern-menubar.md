# Spec 007: 左栏折叠「历史视频」与现代化菜单栏升级

- **状态**: Verified（40/40 pytest 与 JS 单测通过，新版 `dist\GVMTCT\GVMTCT.exe` 编译与冒烟验证通过）
- **关联红线**: C0（通用性）, C5（路径安全与容错）, C6（核心解耦与可写工作目录隔离）

---

## 1. 目标（Goal）

在左栏底部新增默认收起、可随时展开的「历史视频」折叠抽屉（同步提供 `文件 → 最近打开的视频` 级联子菜单），采用“桌面选文件零拷贝书签 + 拖拽/浏览器限量缓存（最多 5 条）”的持久化模型，让用户重开软件也能一键切回最近用过的视频而不撑爆磁盘；同时将顶部菜单栏与下拉菜单全面升级为清爽现代的圆角悬浮风格。

## 2. 非目标（Non-Goals）

- 不修改单层 RGBA 渲染管道与时间轴数据结构（严守 C1/C2）。
- 不复制桌面版通过原生文件框选中的大体积源视频。
- 不自动生成桌面源码 `.zip` 归档包。

## 3. 核心数据与接口契约（Contracts）

### 3.1 数据模型与持久化（`app/models.py`, `app/jobs.py`）
- `VideoSession` 新增可选字段 `source_kind: Literal["cached", "external"] = "cached"`。
- `JobManager` 维护 `recent_videos.json`（位于 `get_work_root()`，严禁写入安装目录）：
  - `MAX_RECENT_VIDEOS = 8`（历史记录最多保留最近 8 条）
  - `MAX_CACHED_RECENT_VIDEOS = 5`（`source_kind="cached"` 缓存文件最多保留最近 5 条，超额自动删除未在运行任务中使用的最旧缓存目录）
  - `register_external_video(video_path: Path) -> VideoSession`：校验存在并探测 `VideoInfo`，同 `resolved` 路径复用 `video_id` 并置顶；
  - `list_recent_videos() -> list[dict]`：返回 `[{video_id, filename, width, height, fps, duration_ms, has_audio, rotation, source_kind, last_used_at, stream_url}]`；
  - `activate_recent_video(video_id: str) -> VideoSession | None`：原文件缺失时自动清理历史条目并返回 `None`；
  - `remove_recent_video(video_id: str) -> bool` / `clear_recent_videos(keep_video_id: str | None = None) -> int`：**仅允许**在 `source_kind == "cached"` 且 `path.resolve().is_relative_to(self.videos_root.resolve())` 时删除缓存目录，绝不触碰用户原视频。

### 3.2 HTTP 与桌面桥接接口（`app/main.py`, `run.py`）
- `POST /api/videos`：返回体附带 `recent_videos`。
- `GET /api/recent-videos` -> `{"videos": [...]}`。
- `POST /api/recent-videos/{video_id}/activate` -> 成功返回视频会话 + `recent_videos`；原文件已移除返回 `404` + `error_code: "recent_video_missing"`。
- `DELETE /api/recent-videos/{video_id}` -> `{"removed": bool, "videos": [...]}`。
- `DELETE /api/recent-videos`（可选 query `keep_video_id`）-> `{"cleared": int, "videos": [...]}`。
- `DesktopApi.pick_video_file()`：原生文件对话框选视频并调用 `register_external_video`（零拷贝）。

### 3.3 现代化菜单栏与左栏抽屉 UI（`web/`）
- 顶栏与下拉项移除旧式 `(F)/(O)/(D)` 括号助记尾巴（保留 `Alt+F/E/V/H` 快捷键），改为圆角内嵌触发态、`8px` 圆角悬浮下拉框、`5px` 内缩圆角菜单项、柔和品牌激活色、SVG `›` 箭头与键帽快捷键；`文件` 菜单新增 `最近打开的视频` 级联子菜单。
- 左栏底部新增 `#recentVideosDrawer`（默认收起，持久化 `musec_recent_videos_open`），显示计数徽章、激活态蓝点、分辨率与时长、悬停单条 `×` 与 `清空`。

## 4. 关键边界条件（Edge Cases）

- 桌面原视频被移动或删除：点击历史项返回 404，前端提示用户并自动移除失效记录。
- 正在运行合成任务的视频会话：缓存清理与清空操作严禁删除其文件。
- 外部原路径历史视频触发 `video_session_expired`：先尝试 `activate` 续期，仅 `state.sourceFile instanceof File` 时回退文件直传。
- `recent_videos.json` 损坏或缺失：静默忽略并重建空列表，绝不阻断启动。

## 5. 验收标准（Acceptance Criteria）

- [x] **AC-1**: 左栏底部存在默认收起且记忆展开状态的「历史视频」抽屉，与 `文件 → 最近打开的视频` 子菜单实时同步。
- [x] **AC-2**: 桌面原生选视频零拷贝记录书签，跨重启可恢复列表；删除或清空历史绝不删除用户原视频；缓存视频超过 5 条自动淘汰最旧缓存。
- [x] **AC-3**: 历史原视频被移除后点击给出友好提示并自动剔除该记录。
- [x] **AC-4**: 顶部菜单栏与下拉菜单升级为现代圆角悬浮风格，无旧括号助记尾巴且 `Alt+F/E/V/H` 依旧可用。
- [x] **AC-5**: 全量 `pytest`、`node --check`、`node --test` 通过；`aoci-musec` 对齐并完成提交推送。

## 6. 验证方式（Verification）

- `.\.venv\Scripts\python.exe -m pytest -q`
- `node --check web\app.js` 与 `node --test tests\js\timeline_core.test.js`
- 核验 `dist\GVMTCT\GVMTCT.exe` 编译（若未被用户窗口占用）并做无头冒烟检查
