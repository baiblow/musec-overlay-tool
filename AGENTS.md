# AGENTS.md — 通用视频素材贴图合成工具协作指引

本仓库采用**轻量 SDD（Spec-Driven Development）**管理架构设计与改动验收。任何 AI Agent 或开发者在修改代码前，均须先了解本文件与 `docs/CONSTITUTION.md`。

---

## 1. 项目定位与本地隔离环境

- **项目目标**：通用的“时间轴（`.srt`）驱动静态图/GIF 贴图合成 MP4”工具（面向交付他人的可打包 Demo，并为二期网页打轴、画布拖拽、多素材包切换与 `pywebview` 桌面端预留接口）。
- **环境隔离原则**：所有运行与打包依赖均收敛在项目根目录内，**不依赖全局安装**：
  - Python 虚拟环境：`.venv\Scripts\python.exe`
  - 随项目自带 FFmpeg：`bin\ffmpeg.exe` 与 `bin\ffprobe.exe`（随许可声明 `bin\FFMPEG_LICENSE.txt`）

常用命令（PowerShell，在项目根目录执行）：

```powershell
# 启动本地开发服务（自动打开或访问终端提示地址）
.\.venv\Scripts\python.exe run.py

# 运行测试套件
.\.venv\Scripts\python.exe -m pytest -q

# 打包为可分发给他人双击运行的便携目录（输出至 dist\MusecOverlayDemo\）
.\.venv\Scripts\python.exe packaging\build_portable.py
```

---

## 2. 分级 SDD 门禁

在动代码前，按改动规模走对应流程：

| 改动级别 | 适用场景 | 必走流程 |
| :--- | :--- | :--- |
| **L1 轻量改动** | 单文件 Bug 修复、文案/样式微调、测试补齐，且**不改变数据结构、接口契约或红线** | 1. 核对 `docs/CONSTITUTION.md` 无违规<br>2. 直接修改代码<br>3. 运行相关测试并验证通过 |
| **L2 跨模块 / 架构改动** | 新增核心功能、修改渲染管道/API 协议/数据模型、修改打包策略、接入二期功能 | 1. 核对 `docs/CONSTITUTION.md`<br>2. 复制 `docs/SPEC_TEMPLATE.md` 在 `docs/specs/` 下编写或更新规格书<br>3. 若涉及交互或规则拍板，先与用户确认<br>4. 按规格书实现并逐条验证所有 AC（Acceptance Criteria） |

---

## 3. 目录分工

```text
code/
├─ AGENTS.md                  # 本协作指引与分级门禁
├─ run.py                     # 统一启动入口（开发/打包通用，绑定空闲端口并打开浏览器）
├─ requirements.txt           # 运行与打包依赖清单
├─ bin/                       # 项目本地便携 ffmpeg.exe / ffprobe.exe（不入 git，打包时随包带走）
├─ docs/
│  ├─ CONSTITUTION.md         # 项目不可违背的工程红线与架构约定
│  ├─ SPEC_TEMPLATE.md        # 新功能精简规格书模板
│  └─ specs/                  # 已落盘的功能规格书（如 001-demo-mvp.md）
├─ app/
│  ├─ runtime.py              # 运行环境与路径解析（兼容源码运行与 PyInstaller 冻结包）
│  ├─ models.py               # 纯数据结构契约（TimelineEvent, LayoutConfig, VideoSession 等）
│  ├─ srt_parser.py           # 单/双时间戳解析（.srt / .lrc / .txt、编码兼容、清屏与重叠裁决）
│  ├─ assets.py               # 素材提供者、安全匹配、等比缩放、左上角对齐、GIF 拆帧缓存
│  ├─ packs.py                # 本地多素材包文件夹扫描、新建与预览解析（一键换肤）
│  ├─ renderer.py             # ffprobe 探测 + RGBA rawvideo 管道推流 + 单次 overlay 合成
│  ├─ jobs.py                 # 后台任务状态机、源视频会话复用与临时目录清理
│  └─ main.py                 # FastAPI 薄路由层与静态页面挂载
├─ packs/                     # 本地可切换素材包文件夹（打包时随程序带走）
├─ web/                       # 极简原生 HTML / CSS / JS 工作台（空格打轴 + 画布拖拽 + 换肤）
├─ packaging/                 # PyInstaller 便携打包脚本与配置
└─ tests/                     # 单元与冒烟测试
```

---

## 4. 版本控制与自动推送约定（已学习固定规则）

- **改完必推**：每当本仓库完成**新增功能**或**修复 Bug**，并跑通相关测试与验证后，必须：
  1. 用 `git status` / `git diff` 核对改动文件，确保不含敏感信息、`.venv/`、`bin/*.exe`、`dist/` 或大体积临时视频；
  2. 按清晰简明的中文提交说明执行 `git add` 与 `git commit`；
  3. 执行 `git push` 推送至当前绑定的远程仓库（严禁强推 `git push --force`）。

---

## 5. 认知索引演进提示

- 当前核心源码约 14 个文件（含测试与规格文档共 24 个），已进入二期多模块协作阶段；如后续继续迭代三期，建议接入 AOCI 仓库认知索引。
