# Spec 001: 通用视频素材贴图合成 Demo MVP 与便携打包

- **状态**: Verified（全部 AC-1 ~ AC-8 已实现并实测通过）
- **关联红线**: C1, C2, C3, C4, C5, C6
- **源规划文档**: `../plan/code_artifact.md`

---

## 1. 目标（Goal）
实现“上传源视频 + `.srt` 时间轴 + 静图/GIF 素材 + `(X, Y)` 与缩放参数 → 后台透明管道渲染 → 前端实时预览并下载 MP4”的完整闭环，并提供面向他人的 Windows 便携一键打包方案（双击启动、无需目标机器安装 Python 或 FFmpeg）。

## 2. 非目标（Non-Goals）
以下属于二期能力，本期仅保留扩展接口，**不实现**：
- 网页端播放视频并敲空格键交互式打轴生成 `.srt`
- 视频画布上鼠标可视化拖拽定位与实时缩放手柄
- 本地多素材包文件夹切换 UI 与 `pack.json` 管理器
- `pywebview` 原生桌面窗口封装（本期采用内置浏览器自动打开模式）

## 3. 核心数据与接口契约（Contracts）

### 3.1 领域模型（`app/models.py`）
- `TimelineEvent(index: int, start_ms: int, end_ms: int, code: str)`
- `LayoutConfig`:
  - `x: int` — 统一局部画布左上角在源视频显示画面中的 X 像素坐标（可为负或超出边缘，由 FFmpeg `overlay` 裁切）
  - `y: int` — 统一局部画布左上角在源视频显示画面中的 Y 像素坐标
  - `scale_mode: Literal["ratio", "width", "height", "box"]`
    - `"ratio"`: 按倍率 `scale_ratio: float`（默认 `1.0`，`> 0`）等比缩放
    - `"width"`: 等比缩放到目标宽度 `target_width: int`
    - `"height"`: 等比缩放到目标高度 `target_height: int`
    - `"box"`: 等比缩放并完整装入 `target_width x target_height` 内
  - `align: Literal["top_left"] = "top_left"`（对齐红线 C2）
- `VideoInfo(width, height, fps: Fraction, duration_ms, total_frames, has_audio, audio_codec, is_vfr, rotation)`
- `RenderResult(output_path, duration_ms, total_frames, canvas_size, missing_codes, warnings)`

### 3.2 核心模块接口（均不依赖 FastAPI）
- `srt_parser.parse_srt_bytes(raw: bytes) -> SrtParseResult(events, warnings)`
- `assets.AssetCatalog.from_directory(directory: Path) -> AssetCatalog`
- `assets.prepare_asset_cache(catalog, codes, layout, max_memory_mb=512) -> PreparedAssetCache`
- `renderer.probe_video(video_path: Path) -> VideoInfo`
- `renderer.render_overlay_video(video_path, events, asset_cache, layout, output_path, on_progress=None) -> RenderResult`
- `jobs.JobManager`：后台线程执行合成任务、跟踪状态（`queued | running | completed | failed`）与进度（`0..100`）、隔离任务临时目录并支持清理。

### 3.3 HTTP API（`app/main.py`）
- `GET /` — 返回极简原生前端页面（`web/index.html`）
- `GET /api/health` — 返回服务状态与 `ffmpeg` / `ffprobe` 就绪状态及来源路径类型
- `POST /api/jobs` — `multipart/form-data` 提交：
  - `video`: 源视频文件
  - `srt`: `.srt` 文件（同时预留 `srt_text` 文本字段供二期打轴直传）
  - `assets`: 多个图片/动图文件（`PNG/JPG/JPEG/WebP/GIF`）
  - `x`, `y`, `scale_mode`, `scale_ratio`, `target_width`, `target_height`
  - 返回 `202 Accepted` + `{job_id, status}`
- `GET /api/jobs/{job_id}` — 返回任务状态、进度百分比、缺失编码列表、告警列表、错误信息、产物预览/下载链接
- `GET /api/jobs/{job_id}/output` — 返回合成 MP4（支持视频流播放与 `?download=1` 强制下载）

### 3.4 便携打包契约（`packaging/build_portable.py` + `run.py`）
- 使用 PyInstaller `--onedir` 打包为 `dist/MusecOverlayDemo/`：
  - 主程序 `MusecOverlayDemo.exe`
  - 随包包含 `web/` 与 `bin/ffmpeg.exe`、`bin/ffprobe.exe`、`bin/FFMPEG_LICENSE.txt`
- 双击启动后：自动查找可用本机端口（优先 `8000`，被占用则顺延或自动分配），启动 FastAPI 服务并自动调用系统默认浏览器打开界面；控制台窗口显示访问地址与关闭提示。

## 4. 关键边界条件与异常处理（Edge Cases）
1. `.srt` 含 UTF-8 BOM、GBK 编码、空行、编码前后空白、非法时间戳块：编码兼容且忽略/告警非法块，不崩溃。
2. `.srt` 时间段重叠：按 `start_ms` 排序，重叠处以后开始的片段为准，写入 `warnings`。
3. 编码缺失对应素材：输出全透明帧，写入 `missing_codes` 与前端提示，任务正常完成。
4. 同名素材同时有 `.gif` 和 `.png`：优先 `.gif`，写入 `warnings`。
5. 不同尺寸素材混用：统一计算最大包围盒 `(canvas_w, canvas_h)`，各素材按原比例缩放后统一贴在局部画布**左上角 `(0, 0)`**。
6. GIF 含局部刷新帧或 `duration=0`：逐帧合成完整 `RGBA` 帧，缺失时长按 `100ms` 兜底；新片段重置为第 1 帧。
7. 源视频无音轨或音轨不兼容 MP4：自动跳过音轨或转 `aac`；输出强制 `yuv420p` + `faststart`。
8. 源视频非整数 FPS（如 `30000/1001`）或 VFR / 带旋转：以 `Fraction` 精确推流，必要时标准化 FPS 与显示方向。
9. FFmpeg `stderr` 日志输出：独立线程排空防止管道死锁，失败时将尾部错误日志附带返回。
10. 超大/超长 GIF 缓存超 `512 MB`：提前拦截并返回可读中文错误。

## 5. 验收标准（Acceptance Criteria）
- [x] **AC-1（健康检查与本地依赖）**：在无全局 FFmpeg 环境下，`GET /api/health` 返回 `ffmpeg_available: true` 且使用项目本地 `bin/` 内的可执行文件。
- [x] **AC-2（字幕解析与容错）**：正确解析 UTF-8/BOM/GBK `.srt`，去除首尾空白，重叠片段按规则覆盖并产出告警。
- [x] **AC-3（静图 + GIF 透明合成）**：端到端测试用真实源视频 + PNG（带透明通道）+ 多帧 GIF + 缺失编码合成 MP4；产物可用 `ffprobe` 校验为 `h264 / yuv420p`、时长与帧率正确、透明区域不发黑、不同尺寸贴图统一左上角对齐、GIF 在新片段重置为第 1 帧、缺失编码记录在 `missing_codes` 且任务成功。
- [x] **AC-4（无音轨与有音轨兼容）**：有 AAC 音轨时无损拷贝音轨，无音轨源视频同样能正常合成导出。
- [x] **AC-5（防死锁与内存护栏）**：管道推流过程中不会因 `stderr` 阻塞卡死；超出内存阈值的缓存请求能返回清晰报错。
- [x] **AC-6（核心解耦）**：单元测试验证 `app/models.py`、`srt_parser.py`、`assets.py`、`renderer.py`、`jobs.py` 在不导入 `fastapi` 的前提下可独立调用。
- [x] **AC-7（前端闭环）**：浏览器打开单页界面可完成文件选择、参数配置、提交任务、查看进度与缺失提示、直接 `<video>` 预览并下载成品 MP4。
- [x] **AC-8（对外便携打包）**：执行 `packaging/build_portable.py` 可产出独立便携目录，脱离源码目录和全局 Python/FFmpeg 环境亦可双击启动并正常响应 `/api/health`。

## 6. 验证方式（Verification）
- 自动化单测与集成测试：`.\.venv\Scripts\python.exe -m pytest -q`
- 便携打包验证：`.\.venv\Scripts\python.exe packaging\build_portable.py` 并独立启动产物验证健康接口与页面渲染。
