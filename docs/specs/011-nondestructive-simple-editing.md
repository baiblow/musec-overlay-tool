# Spec 011: 轻量非破坏性单视频剪辑与音轨波形处理

- **状态**: Verified
- **关联红线**: C0, C1（已澄清 C1.1）, C2–C6（零新增依赖）
- **来源计划单**: `../../plan/musec-v4-03-轻量非破坏性视频剪辑规划.md`

---

## 1. 目标（Goal）
在不引入任何新第三方依赖、不修改原视频文件的前提下，为 GVMTCT 增加轻量化非破坏性单视频剪辑（去头尾、分割、波纹删段与贴图联动）、视频轨音轨波形底纹与实用音频处理（音量 `0%–200%`、静音、首尾淡入淡出），并与离线自动听音及单管道贴图合成一次编码闭环对齐。

## 2. 非目标（Non-Goals）
- 不做多视频文件混剪拼接、画面转场/调色滤镜、多视频画中画、画面裁剪 Crop / 旋转、变速变调。
- 不在剪辑操作时生成中间重编码临时视频，绝不修改用户原视频文件。

## 3. 核心数据与接口契约（Contracts）
- **`app/models.py`**：
  - `VideoClipSegment(clip_id: str, source_start_ms: int, source_end_ms: int)`
  - `VideoEditPlan(clips: tuple[VideoClipSegment, ...], audio_volume: float = 1.0, audio_muted: bool = False, fade_in_ms: int = 0, fade_out_ms: int = 0, seam_declick_ms: int = 8)`
    - `validate(source_duration_ms: int | None = None)`：校验 `1 <= len(clips) <= 50`、`0 <= start < end`、每段 `>= 200 ms`（当源时长 `>= 200 ms`）、升序不重叠、`end <= source_duration_ms`、`0.0 <= audio_volume <= 2.0`（有限数）、`0 <= fade_in_ms/fade_out_ms <= 3000`、`0 <= seam_declick_ms <= 50`。
    - `output_duration_ms -> int`：`sum(c.source_end_ms - c.source_start_ms for c in clips)`。
    - `has_effective_edits(source_duration_ms: int) -> bool`：判断是否存在相对完整原片的任何剪辑/音频修改。
- **`web/timeline-core.js`**（零 DOM 依赖纯数学模块，供前端与 Node 单测共享）：
  - `createDefaultClips(sourceDurationMs)`、`getOutputDurationMs(clips, fallbackMs)`、`isEditPlanModified(clips, audioOpts, sourceDurationMs)`
  - `sourceToOutputMs(clips, srcMs)` / `outputToSourceMs(clips, outMs)`
  - `splitClipAtOutputMs(clips, outMs, minClipMs=200)`
  - `deleteClipRipple(clips, clipId)`
  - `trimClipEdge(clips, clipId, edge, deltaMs, sourceDurationMs, minClipMs=200)`
  - `trimToInOutAtOutputMs(clips, edge, outMs, minClipMs=200)`
  - `remapTimelineEventsForEdit(events, oldClips, newClips)`
- **`app/renderer.py`**：
  - `render_overlay_video(..., edit_plan: VideoEditPlan | None = None)`：
    - 先按既有规则处理 `video_start_offset_sec` 归零与 VFR `fps` 规范化；
    - `len(clips) == 1`：单段 `trim`/`atrim` + `setpts`/`asetpts`（不走 `concat`）；
    - `len(clips) >= 2`：`split` + 各段 `trim/setpts` + 音轨前置 `apad=whole_dur=...` 防短音轨空流 + 接缝 `seam_declick_ms` 微淡化 + 1 次 `concat=n=K:v=1:a={0|1}` 生成 `[base]`/`[aout]`；
    - 叠加钳制后的整片 `fade`/`afade`、`volume` 或静音 `-an`；
    - 有可见贴图事件时严格经唯一 1 次 `overlay=x:y` + 单条 RGBA 管道编码；无贴图事件且带 `edit_plan` 时跳过 RGBA 管道直出 `[base]`（仍保证 `libx264 + yuv420p + faststart`）。
  - `extract_audio_waveform(video_path, video_info, *, bins=1000) -> dict`：FFmpeg 静默解 `4000 Hz` 单声道 `f32le`（带 `CREATE_NO_WINDOW` 与后台排空 `stderr`），NumPy 计算 `bins` 规范化峰值 `[0.0..1.0]`，无音轨返回 `{"has_audio": False, "bins": 0, "peaks": [], "duration_ms": ...}`。
- **`app/pitch_detector.py`**：
  - `detect_monophonic_pitch(..., edit_plan: VideoEditPlan | None = None)`：复用 `edit_plan.clips` 的 `apad + atrim + concat` 滤镜（不套用导出淡入淡出和静音），输出 `.lrc` 时间戳严格对齐成片 `output_ms`。
- **`app/jobs.py` & `app/main.py`**：
  - `GET /api/videos/{video_id}/waveform?bins=1000`（内存按 `(video_id, bins)` 缓存，视频移除/变更自动失效，不写磁盘）
  - `POST /api/videos/{video_id}/detect-pitch` 新增可选 JSON 字段 `edit_plan`
  - `POST /api/jobs` 新增可选表单字段 `edit_plan`（JSON）；当存在有效剪辑改动时允许 `srt`/`srt_text` 为空执行纯剪辑导出
- **`run.py` & 前端**：
  - `DesktopApi.set_dirty_state` 增加 `editDirty` 守卫字段；
  - 时间轴工具条新增紧凑剪辑区（分割 `S`、删段 `Delete`、设入点 `I`、设出点 `O`、音频与淡化弹层、重置剪辑）；视频轨展示多段可点击选中片段、左右裁剪把手与轻量波形底纹；`<video>` 预览带 `isSeekingClipJump` 无缝跳段；`Ctrl+Z` 同快照原子撤回视频剪辑与贴图波纹联动。

## 4. 关键边界条件与异常处理（Edge Cases）
- 仅剩 1 段且达 `200 ms` 下限时禁止删除或继续裁短，输出友好提示。
- 短音轨（音频时长小于视频时长）多段剪辑：`apad` 补齐静音避免 `concat` 失败或漂移。
- 极短成片配大淡入淡出：钳制 `fade_in <= dur/2`、`fade_out <= dur - fade_in`，避免负 `st`。
- `<video>` 音量预览超过 `100%`：预览钳制 `Math.min(1.0, vol)` 防止 `IndexSizeError`，导出按真实 `volume` 增益生效。
- 跳段预览防死循环：`isSeekingClipJump` 守卫 + 最小推进阈值杜绝关键帧回弹卡死。

## 5. 验收标准（Acceptance Criteria）
- [x] **AC-1（纯计算与波纹联动）**：`node --test tests/js/timeline_core.test.js` 全覆盖双坐标系互转、分割、去头尾、波纹删段、入出点与跨切点贴图截断/平移（7/7 通过）。
- [x] **AC-2（渲染输出精度、短音轨与纯剪辑）**：单段 Trim、多段 Split+Delete（含 VFR、短音轨与无音轨）、音量 `150%`/静音/淡入淡出、PTS 偏移剪辑与零贴图纯剪辑均产出 `yuv420p + faststart` MP4，时长误差 `< 100 ms`。
- [x] **AC-3（波形抽样 & 自动听音闭环）**：`/api/videos/{id}/waveform` 正常返回峰值并缓存（无音轨安全返回）；删中间段后自动听音 + 贴图合成时间戳与成片严丝合缝（红/绿贴图像素级实测验证）。
- [x] **AC-4（前端预览、统一撤销与退出守卫）**：跳段预览不死循环、`Ctrl+Z` 原子撤回剪辑与贴图、未导出剪辑触发退出守卫、`>100%` 音量预览不抛错。
- [x] **AC-5（打包冒烟与全量闭环）**：全量 `pytest` 64/64 + `node --test` 7/7 绿、AOCI 对齐；新版 `GVMTCT.exe` 零新增依赖重编（`282.23 MB → 282.29 MB`，仅 `+0.06 MB`）并通过离线波形 + 剪辑 + 听音 + 导出端到端冒烟（输出 1600 ms 精准对齐）。

## 6. 验证方式（Verification）
- `node --check web/timeline-core.js && node --check web/app.js && node --test tests/js/timeline_core.test.js`
- `.\.venv\Scripts\python.exe -m pytest -v`
- `.\.venv\Scripts\python.exe packaging\build_portable.py` + 离线 `.exe` 端到端冒烟验证
