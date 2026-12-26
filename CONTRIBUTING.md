# 贡献指南（Contributing）

感谢你关注并参与 **GVMTCT** 的开发与完善。

## 1. 开发原则与工程红线

提交改动前，请先阅读 [`docs/CONSTITUTION.md`](./docs/CONSTITUTION.md) 与 [`AGENTS.md`](./AGENTS.md)，核心不可突破约束包括：

- **渲染架构**：贴图切换严禁使用 FFmpeg `concat` 或多 `overlay` 串联，必须保持单条 RGBA `stdin` 管道 + 唯一 1 次 `overlay` 输出 `libx264 + yuv420p + faststart`（前置轻量非破坏性剪辑除外）。
- **核心解耦**：`app/` 下核心业务模块（除 `app/main.py` 外）严禁导入 `fastapi` / `starlette`。
- **路径与安全**：禁止写死 `ffmpeg` 路径、禁止向安装目录写入临时文件、禁止未校验的素材编码拼接本地路径。
- **体量控制**：保持零重型 AI 模型、零云端依赖与精简打包体积。

## 2. 本地测试

提交 PR 前请确认全部自动化测试通过：

```powershell
# 后端与端到端测试
.\.venv\Scripts\python.exe -m pytest -q

# 前端语法与纯计算测试
node --check web/timeline-core.js
node --check web/app.js
node --test tests/js/timeline_core.test.js
```

## 3. 提交 Issue 与 Pull Request

- **反馈 Bug**：请附带操作系统版本、复现步骤、源视频编码/分辨率信息（如有）以及错误提示截图或日志片段。
- **提交 PR**：请保持单次 PR 聚焦单一主题；跨模块架构改动建议先在 `docs/specs/` 下参照 `docs/SPEC_TEMPLATE.md` 补充规格说明并附对应单元测试。
- **许可约定**：向本仓库提交贡献即视为同意按根目录 [`LICENSE`](./LICENSE)（GVMTCT Noncommercial + No-Claude License）发布该贡献内容。
