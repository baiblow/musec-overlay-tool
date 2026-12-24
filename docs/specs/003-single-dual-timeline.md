# Spec 003: 时间轴单/双时间戳兼容与手动清屏留白

- **状态**: Verified（全部 AC-1 ~ AC-5 已实现并实测通过）
- **关联红线**: C0, C1, C5, C6
- **源需求文档**: `../plan/plan2.md`（二.3 时间轴解析：单/双时间戳兼容）

---

## 1. 目标（Goal）
在不改动底层视频渲染核心（仍只认统一的内部 `TimelineEvent(code, start_ms, end_ms)` 契约）的前提下，升级时间轴解析模块，使其同时兼容：
- **双时间戳**（如标准 `.srt` 字幕块 `start --> end`）
- **单时间戳**（如 `.lrc` 标签 `[mm:ss.xx]编码`、纯文本行 `00:01.500 编码`、或仅含单时间戳的 `.srt` 风格块）
- **空编码清屏留白**（某条时间记录编码为空时，主动结束上一条素材并保持全透明空帧）

## 2. 非目标（Non-Goals）
- **不开发** 二期单键空格打轴器、画布鼠标拖拽、多素材包切换 UI。
- **不改变** 渲染管线、素材匹配规则或左上角对齐约定。

## 3. 核心契约（Contracts）
- `app/models.py`: `TimelineEvent.end_ms` 支持 `int | None`（`None` 仅在无视频时长的离线解析尾条出现，进入 `JobManager` / `renderer` 时统一解析为 `video_info.duration_ms`）。
- `app/srt_parser.py`: 保持 `parse_srt_text` / `parse_srt_bytes` / `parse_srt_file` 兼容签名，新增可选关键字参数 `default_end_ms: int | None = None`。
- 解析规则：
  1. **双时间戳**：严格保留显式 `[start_ms, end_ms]`。
  2. **单时间戳**：`start_ms` 为进入时间，`end_ms` 自动取下一条记录（无论单/双时间戳或空编码清屏）的 `start_ms`，实现无缝衔接。
  3. **末条单时间戳**：`end_ms` 默认延续到源视频总时长 `default_end_ms`（若 `start_ms >= default_end_ms` 则跳过并告警）。
  4. **空编码清屏**：空编码条目参与衔接与重叠裁决（截断/覆盖前一条），裁决完成后移出渲染列表，使该时段自然输出全透明空帧且不产生误报缺失编码。
  5. **LRC 常见扩展**：支持多时间标签（如 `[00:01.00][00:05.00]A1`），自动忽略元数据头（`[ti:...]`、`[ar:...]`、`[al:...]`、`[by:...]`、`[offset:...]` 等）。
- `app/jobs.py`: 在调用解析前先 `probe_video(video_path)` 获取总时长 `duration_ms`，传给 `parse_srt_bytes(..., default_end_ms=video_info.duration_ms)`。
- `app/renderer.py`: 若调用方直接传入 `end_ms=None` 的末条事件，按 `video_info.duration_ms` 处理。
- `web/index.html` & `app/main.py`: 文件选择器 `accept` 扩展为 `.srt,.lrc,.txt,text/plain`，文案说明同时支持双时间戳与单时间戳。

## 4. 关键边界条件（Edge Cases）
1. 两位百分秒（`.50` -> `500ms`）、一位十分秒（`.5` -> `500ms`）、三位毫秒（`.050` -> `50ms`）均准确换算。
2. 同起点多条单时间戳记录：后一条覆盖前一条（前一条零时长跳过并告警）。
3. 纯数字素材编码（如 SRT 块正文为 `1`）不被误判为下一个块序号。
4. 双/单时间戳混写且发生重叠：统一按“后开始覆盖重叠时段”规则处理并输出告警。
5. GBK / UTF-8 / UTF-8-BOM 编码均兼容。

## 5. 验收标准（Acceptance Criteria）
- [x] **AC-1**：`.lrc` 单时间戳无缝衔接，空编码行 `[00:02.50]` 正确清屏截断上一条且不报缺失编码，末条自动延续到视频结束。
- [x] **AC-2**：LRC 多标签展开与元数据头忽略正常。
- [x] **AC-3**：纯文本单时间戳行（`MM:SS.xx 编码` / `HH:MM:SS,mmm 编码`）与双/单混写 `.srt` 正确解析为 `(code, start_ms, end_ms)`。
- [x] **AC-4**：端到端真视频 + `.lrc` 合成测试通过像素校验（验证无缝切换、空编码留白透明、末条延续至片尾、GIF 新条重置第 1 帧）。
- [x] **AC-5**：原有一期全部 8 项测试保持通过，便携包重新打包并通过独立启动冒烟验收。
