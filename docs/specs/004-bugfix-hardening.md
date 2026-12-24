# Spec 004: 全量 Bug 修复与稳定性加固（第 1 轮，Batch 1–6）

- **状态**: Verified（全部 Batch 1–6 / AC-B1 ~ AC-B6 已实现并全量 35/35 实测通过）
- **关联红线**: C0, C1, C2, C3, C4, C5, C6
- **来源任务单**: `../plan/musec-bug-1-01-*.md` ~ `../plan/musec-bug-1-06-*.md`

---

## 1. 目标（Goal）
按模块依赖自底向上分 6 批修复经实测核实的 23 处前后端、渲染、会话与桌面启动缺陷，保证全部既有 19 项测试继续通过并补齐回归测试。

## 2. 非目标（Non-Goals）
- 不引入 MIDI 解析或听音识谱（遵守 C0）。
- 不破坏单条 RGBA 管道 + 单次 `overlay` 架构（遵守 C1）及核心模块禁导入 FastAPI 红线（遵守 C6）。
- 不引入前端打包工具链，保持原生 HTML/CSS/JS。

## 3. 核心契约与已拍板决策（Contracts & Decisions）
- **DEC-1（导入文件单真相源）**：前端「导入文件」选中 `.srt`/`.lrc`/`.txt` 后自动调用 `/api/timeline/parse` 载入下方时间表，同步重置游标、预览与缺图检查。
- **DEC-2（同名素材包智能合并覆盖）**：`PackManager.create_or_update_pack` 写盘前以 Pillow 验真全部图片字节，拒绝损坏/伪造文件；写入时保留不重名旧素材，清理同归一化主干的旧扩展名文件（避免旧 GIF 压死新 PNG），并在 `PackInfo.revision` 暴露内容版本摘要。
- **DEC-3（浏览器模式受控退出）**：仅在浏览器模式或桌面回退浏览器时启用 `/api/shutdown` 与页面右上角「退出本地服务」按钮；桌面窗口模式不展示。
- **Batch 1 底层契约**：
  - `app/models.py`: `LayoutConfig.validate()` 拦截非有限 `scale_ratio`（`NaN` / `Infinity`）。
  - `app/srt_parser.py`: 定义 `CLEAR_SCREEN_TOKENS = {"-", "空", "清屏", "clear", "none", "blank"}` 与 `is_clear_code()`/`normalize_timeline_code()` 统一前后端清屏语义；支持 ≥100 分钟 LRC/长时长时间戳（`\d+`）；`default_end_ms=None` 时末尾空编码清屏行仍参与重叠截断。
  - `app/packs.py`: `is_safe_pack_name()` 拦截带扩展名的 Windows 保留设备名（如 `CON.pack`）；实现 DEC-2 校验、同主干替换与 `PackInfo.revision`。

## 4. 验收标准（Acceptance Criteria）
- [x] **AC-B1（Batch 1 底层契约）**：`NaN`/`Inf` 缩放比例被拦截；6 种清屏词均正确截断且不报缺图；`[100:00.000]A1` 正常解析；`default_end_ms=None` 时末尾清屏行截断前序双时间戳；假图片/损坏图片与 `CON.pack` 被拒收；同名包新传 `PNG` 自动替换旧 `GIF` 且 `revision` 变化；核心模块零 FastAPI 导入。
- [x] **AC-B2（Batch 2 渲染与任务）**：WebM 1000fps 护栏、1s 视频+3s 音频 `-shortest` 对齐、非零相对 PTS 音画同步、尾帧不闪断、超 TTL 活跃会话防误删、`get_job()` 快照隔离。
- [x] **AC-B3（Batch 3 HTTP 接口）**：`/api/timeline/parse` 可选保留清屏点、`/api/packs` 透出 `revision` + 预览 `no-cache`、`/api/jobs` 过期标识与 `NaN` 拦截、受控 `/api/shutdown`。
- [x] **AC-B4（Batch 4 前端工作台）**：防长按连发与焦点滞留、DEC-1 自动载入、重叠逆序预览、切视频去竞态与清旧尺寸、高度/比例竖向缩放、导出 `.lrc` 保留清屏、安全 DOM、缓存击穿、拖拽防出界与真 FFmpeg 来源。
- [x] **AC-B5（Batch 5 启动器与打包）**：桌面失败回退不误杀服务、Windows `Ctrl+C` 可中断、DEC-3 浏览器模式退出通道。
- [x] **AC-B6（Batch 6 全量收尾）**：全量 35/35 `pytest` 通过、`aoci-musec` 增量对齐、Git 推送完成。

## 5. 验证方式（Verification）
- `.\.venv\Scripts\python.exe -m pytest -v`
