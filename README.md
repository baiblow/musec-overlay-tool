<p align="center">
  <img src="web/logo.png" alt="GVMTCT Logo" width="76" height="76" />
</p>

<h1 align="center">GVMTCT</h1>

<p align="center">
  <strong>通用视频素材贴图合成工具（General Video Material &amp; Timeline Compositing Tool）</strong>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-Noncommercial%20%2B%20No%20Claude-orange.svg" alt="License: Noncommercial + No Claude" /></a>
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6.svg" alt="Platform: Windows" />
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB.svg" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Runtime-100%25%20Offline-2ea44f.svg" alt="100% Offline" />
</p>

**GVMTCT** 是一款完全离线、轻量化的桌面视频贴图合成工作台。通过时间轴（`.srt` / `.lrc` / `.txt`）将静态图与循环 GIF 透明叠加到 MP4 视频中，同时内置**非破坏性单视频剪辑、音轨波形可视化、成片音量/淡入淡出处理**以及**纯 NumPy 离线单音乐器自动听音导轴**，无需云端服务或重型 AI 模型。

---

## 核心特性

- **单管道透明贴图合成**：将命中的静图（PNG / WebP / JPG）与循环动图（GIF）统一缩放到局部 RGBA 画布左上角 `(0, 0)` 对齐，通过单条 `rawvideo` stdin 管道 + 单次 FFmpeg `overlay` 编码输出通用可播 MP4（`libx264 + yuv420p + faststart`）。
- **整文件夹素材管理与一键换肤**：按「图片主干名 = 时间轴编码」（不区分大小写）自动递归识别整套图片文件夹，支持单张覆盖/排除、实时预览与免重传源视频快速换套重导。
- **非破坏性单视频剪辑与波形可视化**：视频轨自动绘制音轨峰值波形，支持播放头分割（`S`）、标记出入点（`I` / `O`）、波纹删除（`Delete`，贴图自动同步截断与前移）、无缝跳段预览与零贴图纯剪辑直出，绝不改写原视频文件。
- **实用音频处理**：支持 `0%–200%` 成片音量增益、一键静音导出、`0–3 s` 首尾音画淡入淡出及剪辑接缝防爆音微淡化。
- **三合一时间轴工作流**：
  - **导入文件**：兼容双时间戳 `.srt` 与单时间戳 `.lrc` / `.txt`（多编码回退、清屏留白、重叠裁决、`.lrc` 自动记忆排版坐标）；
  - **离线自动听音**：纯 Python + NumPy 零混叠 FFT-YIN + Viterbi 音高识别，面向笛/箫/竖笛/口风琴/萨克斯/二胡/小提琴等单音乐器独奏，并自动与当前剪辑片段对齐；
  - **手动打轴**：有序编码清单 + 空格实时踩点 + `C` 清屏 + 退格撤回自动回退 1 秒。
- **原生体验桌面工作台**：基于 `pywebview` + Win32 原生无边框窗口子类化，支持 Windows 原生动画与 Win11 圆角/深浅主题边框同步、6 组桌面菜单栏、20 步统一 `Ctrl+Z` 撤销与未保存退出守卫。

---

## 快速开始

### 方式一：免安装便携版（普通用户推荐）

1. 前往本仓库 **[Releases](https://github.com/baiblow/musec-overlay-tool/releases)** 页面下载最新的 `GVMTCT-便携版.zip`。
2. **完整解压**到任意本地目录（勿在压缩包预览窗口中直接双击）。
3. 双击目录中的 `GVMTCT.exe` 启动（自带 FFmpeg，无需安装 Python）；若个别系统无法打开独立窗口，可双击 `使用浏览器模式启动.bat` 回退至浏览器运行。

详细操作说明与快捷键速查见 **[《使用手册》](./docs/USER_MANUAL.md)**。

### 方式二：源码运行（开发者）

环境要求：Windows 10/11、Python 3.11+、FFmpeg / FFprobe（放入项目 `bin/` 目录或配置至系统 `PATH`）、Node.js 18+（仅用于运行前端纯计算单测）。

```powershell
# 1. 克隆仓库
git clone https://github.com/baiblow/musec-overlay-tool.git
cd musec-overlay-tool

# 2. 创建本地虚拟环境并安装依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. 准备 FFmpeg（将 ffmpeg.exe 与 ffprobe.exe 放入 bin/ 目录，或确保在系统 PATH 中）

# 4. 启动本地工作台（自动打开桌面窗口，无 GUI 时自动回退浏览器）
.\.venv\Scripts\python.exe run.py
```

#### 运行测试与编译便携包

```powershell
# Python 单元与端到端测试（64 项）
.\.venv\Scripts\python.exe -m pytest -q

# 前端纯计算模块测试（7 项）
node --test tests/js/timeline_core.test.js

# 编译免安装便携目录（输出至 dist\GVMTCT\，需先在 bin\ 放置 ffmpeg.exe / ffprobe.exe）
.\.venv\Scripts\python.exe packaging\build_portable.py
```

---

## 目录结构

```text
.
├─ run.py                    # 统一启动入口（FastAPI + pywebview 原生无边框窗口控制）
├─ requirements.txt          # Python 运行、测试与打包依赖清单
├─ app/
│  ├─ models.py              # 纯 Python 数据契约（TimelineEvent / LayoutConfig / VideoEditPlan 等）
│  ├─ runtime.py             # 开发态与冻结态路径、临时目录及 FFmpeg 二进制解析
│  ├─ srt_parser.py          # .srt / .lrc / .txt 解析、多编码回退、清屏与排版头提取
│  ├─ assets.py              # 安全递归扫描、分层排除覆盖、RGBA 统一画布缓存与 GIF 解码
│  ├─ renderer.py            # ffprobe 探测、音轨波形抽样、非破坏性切片与单管道 overlay 合成
│  ├─ pitch_detector.py      # 纯 NumPy 离线单音乐器 FFT-YIN + Viterbi 音高识别
│  ├─ jobs.py                # 后台合成与听音任务状态机、历史视频去重与内存波形缓存
│  └─ main.py                # FastAPI 薄路由层与静态资源挂载
├─ web/                      # 零构建原生 HTML / CSS / JS 四区剪辑工作台
│  ├─ timeline-core.js       # 零 DOM 依赖时间轴与双坐标系剪辑纯计算模块（UMD）
│  ├─ index.html / style.css / app.js
├─ packaging/                # PyInstaller 便携打包脚本与矢量图标生成
├─ docs/
│  ├─ USER_MANUAL.md         # 分发用户使用手册
│  ├─ CONSTITUTION.md        # 不可违背的工程红线与架构契约（C0–C6）
│  └─ specs/                 # 历次迭代规格书与验收记录（001–011）
├─ demo_samples/             # 示例时间轴与演示素材
└─ tests/                    # Python 与 Node.js 自动化测试套件
```

---

## 参与贡献

欢迎提交 Issue 与 Pull Request，贡献前请先阅读 **[CONTRIBUTING.md](./CONTRIBUTING.md)** 与工程红线 **[docs/CONSTITUTION.md](./docs/CONSTITUTION.md)**。

---

## 许可协议与第三方声明

- **本项目源码与文档**：采用 **[GVMTCT Noncommercial + No-Claude License](./LICENSE)**（基于 `PolyForm Noncommercial License 1.0.0` 修改并附加 No-Claude 排除条款，属非商业源码公开协议）：
  - **允许**：个人免费使用、学习研究、公益/教育等非营利使用与免费分享；用户使用本软件导出的个人视频和时间轴文件归创作者本人所有，不受本软件非商业限制；
  - **严禁**：出售、转售、打包收费、换皮牟利或任何商业获利行为（商业授权请另行联系作者）；
  - **排除对象**：明确禁止 Anthropic, PBC 及其旗下 Claude 系列模型、爬虫与训练/评估管线访问、抓取或训练本项目内容。
- **第三方组件**：预编译便携包随附的 FFmpeg / FFprobe 遵循 **GNU GPL v3**，其余依赖许可明细见 **[THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)** 与 **[bin/FFMPEG_LICENSE.txt](./bin/FFMPEG_LICENSE.txt)**。

---

## 致谢（Acknowledgements）

- **许可文本参考**：感谢 [PolyForm Project](https://polyformproject.org/) 提供的 `PolyForm Noncommercial License 1.0.0` 非商业软件许可蓝本，以及开源社区 `MITNC-1.0` 对 No-Claude 排除条款的起草参考。
- **工程方法与协作工具**：本项目采用轻量级 **SDD（Spec-Driven Development，规格驱动开发）** 维护迭代契约（见 [`docs/CONSTITUTION.md`](./docs/CONSTITUTION.md) 与 `docs/specs/`），并感谢 **AOCI** 提供仓库级认知索引工具支持（仓库中的 `aoci*.txt` 与 `.aoci/` 仅用于辅助跨会话代码认知对齐）。
- **开源基石**：感谢 [FFmpeg](https://ffmpeg.org/)、[Python](https://www.python.org/)、[FastAPI](https://fastapi.tiangolo.com/)、[Pillow](https://python-pillow.org/)、[NumPy](https://numpy.org/)、[pywebview](https://pywebview.flowrl.com/) 与 [PyInstaller](https://pyinstaller.org/) 等优秀开源项目。
