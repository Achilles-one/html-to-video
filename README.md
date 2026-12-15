# HTML to Video · 动态网页导出器

将本地 HTML 动画导出为高清 MP4，适合电子贺卡、粒子特效、动态圣诞树和 Canvas 创意网页。支持批量转换，**每段视频会自动保存一张相同分辨率的首帧 PNG**。原始网页保持不变。

## 选哪个版本？

**只需选一个。** 想双击打开、用鼠标操作，推荐 Windows 桌面版。想用命令行批量处理或自己改代码，选 Python 脚本版。

### Windows 桌面版 · 图形界面，免装 Python

**[下载 Windows 桌面版 ZIP（52.9 MiB）](https://github.com/Achilles-one/html-to-video/releases/download/v0.1.1/HTML-to-Video-v0.1.1-Windows-x64.zip)**

- **文件名**　`HTML-to-Video-v0.1.1-Windows-x64.zip`
- **打开方式**　选择「全部解压」，双击 `HTML-to-Video.exe`。
- **运行环境**　Windows 10 / 11 x64，需安装 Chrome 或 Edge。首次导出时若缺少 FFmpeg，程序会提示下载。

**v0.1.1 Beta** · Windows 10 / 11 · 未签名 · [SHA-256 校验文件](https://github.com/Achilles-one/html-to-video/releases/download/v0.1.1/HTML-to-Video-v0.1.1-Windows-x64.zip.sha256) · [发布说明](https://github.com/Achilles-one/html-to-video/releases/tag/v0.1.1)

### Python 脚本版 · 命令行，需配置环境

**[下载 Python 脚本版 ZIP](https://github.com/Achilles-one/html-to-video/releases/download/v0.1.1/HTML-to-Video-Python-Script.zip)** · [安装教程](examples/python-script/README.md) · [查看脚本源码](examples/python-script/) · [查看发布附件](https://github.com/Achilles-one/html-to-video/releases/tag/v0.1.1)

- **文件名**　`HTML-to-Video-Python-Script.zip`
- **打开方式**　按教程配置环境后，运行 `convert.py` 或双击批处理文件。脚本优先启动 Chrome，启动失败时自动尝试 Edge。
- **运行环境**　需自行安装 Python 3.12、Playwright 和 Chrome 或 Edge，导出 MP4 还需配置 FFmpeg。

> GitHub 自动生成的 `Source code (zip)` 是整个项目的源码，和上面两个压缩包不同。

## Windows 桌面版使用指南

1. 打开解压后的程序。请保留整个文件夹，单独移出 EXE 会导致启动失败。
2. 点击「＋ 添加」，选择一个或多个可信的 `.html` 或 `.htm` 文件。网页引用的图片、脚本和字体请保留在原来的相对位置。
3. 如需查看动画，点击文件旁的「查看网页」或双击文件名。确认后，网页会在独立浏览器窗口中播放。只添加文件不会运行网页。
4. 选择画面比例和输出位置，点击「导出 MP4」或「批量导出 MP4」。默认设置是 **1080 × 1440、30 FPS、3 秒**，动画先运行 1.2 秒再开始取帧。

![文件管理主界面，左侧可逐个查看网页，右侧设置视频参数和保存位置](docs/screenshots/main.png)

### 首次导出需要下载什么？

电脑上需要有 Chrome 或 Edge。便携包已包含程序运行所需的 Python、Tk 和 Playwright 驱动，无需安装开发工具或配置环境变量。

**标准版不内置 FFmpeg。** 如果电脑上没有可用的 FFmpeg，首次导出时会提示下载。确认后，程序从 GitHub 下载 FFmpeg 9.1（约 119 MB），自动校验并保存到本机。

同一 Windows 用户后续导出会复用本机副本。网页资源都在本地时，可以离线导出。更换用户或清除缓存后可能需要重新下载。仅查看网页无需 FFmpeg。

## 批量导出与保存

导出时，左侧列表显示每个文件的状态，下方显示总进度和当前渲染帧数。右侧保留本次导出设置。单个网页失败时，其余文件会继续处理，点击失败项可查看详情。

![批量导出进行中，列表分别显示已完成、正在渲染和等待中的文件](docs/screenshots/batch.png)

点击「打开目录」查看结果。默认输出位置是用户目录下的 `Videos\HTML to Video`。例如，导出 `星空贺卡.html` 会得到以下两个文件。

- `星空贺卡.mp4` 为无声 H.264 视频。
- `星空贺卡-preview.png` 为预运行结束后截取的视频首帧，可用作封面。

重名文件会自动编号。取消任务会保留已完成的视频和已保存的首帧图片。移除文件和清空列表只影响当前列表。

### 在手机上制作实况照片

将原始 MP4 以文件方式传到手机，保存到相册。如果设备支持「视频转实况」，在相册的编辑或更多菜单中选择该功能并另存。具体入口取决于设备和系统，本工具不直接生成 Live Photo。

## 常见问题

**为什么查看网页和导出的视频构图不同？**

查看时，动画按浏览器窗口大小和实际时间播放。导出时，程序按指定尺寸重新加载网页。响应式布局、随机粒子和字体差异都可能改变画面。导出范围为当前视口，超出视口的内容不会自动拼接。画面尚未加载完整时，可增加预运行时间。

**为什么导出 3 秒的视频需要更长时间？**

默认设置需要逐帧渲染 90 张高清图片，再合成为视频。复杂动画会花费更多时间。长视频可能占用数 GB 临时空间，请留足输出盘空间，或降低分辨率、帧率和时长。

**浏览器启动或 FFmpeg 下载失败怎么办？**

在「高级设置」中切换 Chrome 或 Edge。如果下载失败，检查网络，或手动选择可信且支持 libx264 的 x64 版 `ffmpeg.exe`。缓存目录为 `%LOCALAPPDATA%\HTML-to-Video\9.1`。需要反馈问题时可从「查看日志」复制详情，分享前请隐去私人路径。

**如何核对 Windows 便携版下载文件？**

当前版本未签名，Windows 可能显示 SmartScreen 提示。请下载上方的 ZIP 和 [SHA-256 校验文件](https://github.com/Achilles-one/html-to-video/releases/download/v0.1.1/HTML-to-Video-v0.1.1-Windows-x64.zip.sha256)。在下载目录用 PowerShell 运行以下命令，将结果与校验文件对比。来源不明或校验不符时停止运行，请勿关闭系统防护。

```powershell
Get-FileHash .\HTML-to-Video-v0.1.1-Windows-x64.zip -Algorithm SHA256
```

## 安全和兼容范围

只查看或导出可信网页。HTML 能执行 JavaScript，本工具不适合分析恶意代码。查看和导出均使用临时浏览器会话，保留 Chromium 沙箱，默认限制网页 HTTP(S) 和 WebSocket 请求。查看窗口会在切换网页、开始导出或退出程序时关闭。

应用不上传作品，不含遥测、账号或广告。网页联网限制无法隔离所有通信、本地资源或浏览器后台行为。关闭「限制网页联网」后，网页脚本可以向外发送数据。用户确认的 FFmpeg 下载独立于此开关。

优先支持资源自包含的 JavaScript 和 Canvas 动画。原生 CSS 动画、WebGL、音视频、远程资源和需要登录的网页可能无法同步或完整渲染。

## 开发与构建

使用 Python 3.12 x64，在项目根目录运行以下 CMD 命令。

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

独立脚本包可在仓库根目录运行 `python examples/package_script.py` 生成。输出为 `dist/HTML-to-Video-Python-Script.zip`，仅包含示例源码、说明、许可证和空输入目录等指定文件。若已存在同名包，请先将旧包改名保存。

运行 `build-windows.bat` 执行测试、PyInstaller 目录打包和解压后验收，Windows 便携版 ZIP、对应的 SHA-256 文件和独立 Python 脚本 ZIP 输出到 `dist`。构建需要 Edge、可访问 PyPI 和 GitHub。也可在 GitHub Actions 手动运行 Windows portable candidate。工作流仅上传构建产物，不自动发布 Release。

引擎通过 Playwright 虚拟时钟逐帧推进网页动画，使用 FFmpeg 以 libx264、CRF 16、yuv420p 和 faststart 合成视频。支持 3:4、9:16、1:1、16:9 和自定义比例。宽高须为偶数，单边最多 4096 像素，总像素不超过 4096 × 2160。帧率 1–60 FPS，时长 0.1–30 秒，预运行 0–30 秒。

[更新日志](CHANGELOG.md) · [第三方组件与授权](THIRD_PARTY.md)

## 许可证

本项目自有代码采用 [MIT 许可证](LICENSE)。Copyright (c) 2026 Achilles-one。

第三方组件保留各自的许可证，详见[第三方组件与授权](THIRD_PARTY.md)。
