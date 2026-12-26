# 第三方开源组件与许可声明（Third-Party Notices）

本项目（GVMTCT）自身源码采用根目录 [LICENSE](./LICENSE) 中的 **GVMTCT Noncommercial + No-Claude License**（基于 [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0) 修改并附加 No-Claude 排除条款）发布。

本项目依赖或随预编译 Windows 便携版分发的第三方组件各自保留其原始版权与开源协议：

## 1. 随预编译便携包分发的独立外部可执行程序

| 组件 | 协议 | 说明 |
| :--- | :--- | :--- |
| **FFmpeg / FFprobe** | **GNU General Public License v3.0 (GPL-3.0)** | 本仓库源码树不含二进制文件；Windows 便携发布包（`GVMTCT-便携版.zip`）在 `bin/` 目录随附未修改的 `ffmpeg.exe` 与 `ffprobe.exe`，并通过独立子进程调用。完整 GPLv3 许可文本见 [`bin/FFMPEG_LICENSE.txt`](./bin/FFMPEG_LICENSE.txt)，FFmpeg 官方源码可在 <https://ffmpeg.org/download.html> 获取。 |

## 2. Python 运行与打包依赖（见 `requirements.txt`）

| 组件 | 常见开源协议 | 用途 |
| :--- | :--- | :--- |
| **FastAPI** | MIT | 本地轻量 HTTP 接口层 |
| **Uvicorn** | BSD-3-Clause | 本地 ASGI 服务运行器 |
| **python-multipart** | Apache-2.0 | 表单与本地文件流式上传解析 |
| **Pillow** | MIT-CMU | 静图缩放、EXIF 旋正与 GIF 完整帧解码 |
| **NumPy** | BSD-3-Clause | 离线 FFT-YIN 单音听音与音轨波形峰值计算 |
| **pywebview** | BSD-3-Clause | Windows 原生桌面窗口宿主 |
| **PyInstaller** | GPL-2.0-or-later with Bootloader Exception | 构建免安装 Windows 便携目录 |
| **pytest / httpx** | MIT / BSD-3-Clause | 开发期单元测试与接口集成测试（不打入便携成品） |

如对上述组件版权或分发合规有任何疑问，请通过 GitHub Issues 联系维护者。
