# Spec 010: 第一档单音乐器离线自动听音导轴

- **状态**: Verified（全部 AC-1 ~ AC-5 实现，57/57 pytest、5/5 Node 单测及编译后 `GVMTCT.exe` 离线自动听音端到端冒烟全通）
- **关联红线**: C0（已修订 C0.2）, C4.1（排空 stderr 防死锁）, C5, C6（核心解耦与离线便携打包）
- **来源计划单**: `../../plan/musec-v4-02-单音乐器离线自动听音导轴规划.md`

---

## 1. 目标（Goal）
为 GVMTCT 新增完全离线、乐器中立的第一档单音乐器音高辅助识别能力：通过纯 `numpy` 零混叠 FFT-YIN 与首谷保送多候选维特比平滑，从当前源视频音轨异步提取音符与静音清屏点，一键填入工作台时间轴供微调、导出 `.lrc` 或直接合成 MP4。

## 2. 非目标（Non-Goals）
- 不接入重型神经网络/AI 扒谱模型、云端 API、`scipy` / `librosa` / PyTorch / ONNX。
- 不支持多音和弦识别、人声伴奏分离、无固定音高打击乐分类或 MIDI 解析。
- 不绑定或硬编码任何单一乐器。

## 3. 核心数据与接口契约（Contracts）
- **`app/models.py`**：
  - `PitchDetectConfig`:
    - `range_preset`: `"assets" | "high" | "mid" | "low" | "all"`（默认 `"assets"`）
    - `accidental_mode`: `"auto" | "sharp" | "flat" | "natural"`（默认 `"auto"`）
    - `sensitivity`: `"standard" | "fast" | "strict"`（默认 `"standard"`）
    - `min_note_ms`: `int | None = None`（可选覆盖灵敏度默认值，范围 `20..2000`）
    - `min_silence_ms`: `int = 120`（范围 `30..5000`）
    - `max_gap_merge_ms`: `int = 45`（范围 `0..500`）
    - `ref_a4_hz`: `float = 440.0`（范围 `400.0..480.0`，拦 `NaN/Inf`）
    - `split_repeated_notes`: `bool = False`
    - `known_codes`: `tuple[str, ...] = ()`
    - `f_min_hz`: `float | None = None`, `f_max_hz`: `float | None = None`（可选显式频段，校验 `30 <= f_min < f_max <= 4000`）
    - `max_duration_ms`: `int = 1_800_000`（30 分钟上限）
    - `validate()` 拦截所有 `NaN/Inf`、越界与非法枚举并抛中文 `ValueError`。
  - `PitchDetectResult`: `events: list[TimelineEvent]`（单时间戳风格 `explicit_end=False`，携带精确 `start_ms`/`end_ms` 及清屏事件 `code=""`）、`lrc_text: str`、`warnings: list[str]`、`stats: dict`（含 `note_count`, `clear_count`, `detected_min_note`, `detected_max_note`, `matched_ratio`, `unmatched_codes`, `elapsed_ms`, `range_used`）。
  - `PitchTaskRecord`: `task_id`, `video_id`, `status`（`"queued" | "running" | "completed" | "failed" | "cancelled"`）, `progress`, `stage_text`, `result`, `error`, `created_at`, `updated_at`, `cancel_event`。
- **`app/pitch_detector.py`**（纯 Python + `numpy`，严禁导入 `fastapi`/`starlette`）：
  - `PitchDetectError(RuntimeError)`、`PitchDetectCancelled(RuntimeError)`
  - `detect_monophonic_pitch(video_path, video_info, config, *, on_progress=None, cancel_event=None, clip_segments=None) -> PitchDetectResult`
  - 内部流式分块（10 秒，重叠 `N - hop`）解码 `22050 Hz` 单声道 `f32le`，同步遵循 `renderer.py` 的 `video_start_offset_sec` 裁剪并加 `aresample=async=1:first_pts=0` 对齐起点，独立后台线程排空 `stderr`，Win32 带 `CREATE_NO_WINDOW` 零黑框。
  - 首谷保送 FFT-YIN（`N=2048, W=1024, hop=256, fft_size=4096`）提取最多 `K=6` 个去重候选，全轨自适应静音门限 + 向量化维特比解码抗八度跳变，支持等音异名匹配（保留用户原大小写）与可选同音吐音重触发切分。
- **`app/jobs.py` & `app/main.py`**：
  - `POST /api/videos/{video_id}/detect-pitch` → `202 Accepted` `{task_id, video_id, status}`（视频缺失 `404`，无音轨或参数非法 `400`）
  - `GET /api/pitch-tasks/{task_id}` → `200 OK` `{task_id, video_id, status, progress, stage_text, events?, lrc_text?, warnings?, stats?, error?}`
  - `POST /api/pitch-tasks/{task_id}/cancel` → `200 OK` `{task_id, cancelled, status}`
  - 独立 `_pitch_executor`；`_active_video_ids_locked()` 与 `cleanup_expired_jobs()` 保护活跃听音任务的 `video_id`；`shutdown()` 先取消活跃听音任务并终止其 FFmpeg 子进程再停池。
- **`web/index.html` / `web/style.css` / `web/app.js`**：
  - 左栏「时间轴来源」升级为三模式整行三等分切换：`导入文件 | 手动打轴 | 自动听音`（默认 `导入文件`；`auto` 模式下空格键保持播放/暂停）。
  - 顶栏 `文件` 菜单新增「从源视频自动识别时间轴…」。
  - 点击识别前自动等待后台视频上传或按需补传；轮询强校验 `task.video_id === state.videoSessionId`；写入时间轴前调 `pushTimelineUndoSnapshot()`、`clearSavedTimelineTarget()`、置 `preferredSaveFormat = "lrc"` 与 `dirty.timeline = true`；支持一键「立即导出 .lrc」。

## 4. 关键边界条件与异常处理（Edge Cases）
- 无音轨视频：提交即返回 `400` 与明确中文提示；超时长（>30 分钟）返回清晰中文提示。
- 全静音/极低噪音轨（峰值 `< -50 dB`）：安全返回 0 音符与提示，绝无 `NaN`/零除。
- 高音谐波/倍周期竞争（如 `A5`）：首谷保送机制避免 `3τ/5τ/7τ` 挤出真实基频，`assets` 自动音域上限封顶 `C7`。
- 含 `#` 编码（如 `C#5`）：`is_safe_asset_code`、`srt_parser`、预览 URL `encodeURIComponent` 全链路安全无截断。
- 任务取消与切视频：立即终止该任务自有 FFmpeg 子进程，绝不误杀并行渲染进程；切视频自动取消旧任务并忽略过期回包。

## 5. 验收标准（Acceptance Criteria）
- [x] **AC-1（精度与确定性单测）**：合成含 2/3 次谐波与静音段的单音视频（`A4 -> B4 -> C#5 -> 静音 -> A5`），单测验证音名 100% 准确、零八度跳变、静音段输出清屏点、起止时间误差 `< 60 ms`（含 PTS 偏移视频对齐验证）。
- [x] **AC-2（等音异名对齐 & `#` 回归）**：`known_codes=["a4", "b4", "Db5", "a5"]` 且 `accidental_mode="auto"` 输出 `a4, b4, Db5, a5`（匹配率 100%）；验证 `C#5` 经 `srt_parser` 与预览 URL 编码全链路正常。
- [x] **AC-3（边界与并发安全）**：无音轨返 `400`、全静音返 0 音符无 `NaN`、非法参数被 `validate()` 拦截、取消任务立刻终止自有 FFmpeg 无残留、活跃听音视频不被 `cleanup_expired_jobs()` 误删。
- [x] **AC-4（核心解耦与零黑框）**：`app/pitch_detector.py` 纳入 `tests/test_skeleton.py` 禁导入 `fastapi`/`starlette` 检查；Win32 解音带 `CREATE_NO_WINDOW` 且后台排空 `stderr`。
- [x] **AC-5（前端交互、打包冒烟与闭环）**：`auto` 模式空格正常播控、三模式切换条整行不溢出、可 `Ctrl+Z` 撤销且不误覆写旧保存文件、支持一键导出 `.lrc`；全量测试绿、AOCI 对齐、新版 `GVMTCT.exe` 离线冒烟跑通自动听音接口。

## 6. 验证方式（Verification）
- `.\.venv\Scripts\python.exe -m pytest -v`
- `node --check web/app.js && node --check web/timeline-core.js && node --test tests/js/timeline_core.test.js`
- `.\.venv\Scripts\python.exe packaging\build_portable.py` 并对打包后的 `dist\GVMTCT\GVMTCT.exe` 执行离线自动听音 HTTP 端到端冒烟验证
