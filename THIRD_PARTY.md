# 第三方组件和发布边界

本项目的 [MIT 许可证](LICENSE) 只适用于自有代码。以下组件保留各自许可证。独立 Python 脚本包只提供源码、说明、依赖清单及许可证等文件，不附带 Python、Playwright、浏览器或 FFmpeg。下表说明 Windows 便携版的组件。便携版目录的 licenses/ 由打包脚本从实际环境、驱动包和仓库收集。

| 组件 | 许可与随附材料 |
| --- | --- |
| [Python 3.12.10](https://www.python.org/psf/license/) | PSF 及所含组件条款，Python.txt |
| [Tcl/Tk 8.6](https://www.tcl-lang.org/software/tcltk/license.html) | Tcl.txt、Tk.txt。另附 libffi、OpenSSL、Expat 文本 |
| [Playwright Python](https://github.com/microsoft/playwright-python) 和驱动 | Apache-2.0，playwright-LICENSE、driver-package-LICENSE、NOTICE、ThirdPartyNotices |
| [Node.js](https://github.com/nodejs/node) | 仅驱动使用，driver-LICENSE 含第三方条款 |
| [greenlet](https://github.com/python-greenlet/greenlet) | greenlet-LICENSE 与 LICENSE.PSF |
| [PyInstaller](https://pyinstaller.org/en/stable/license.html) | GPL 及引导程序例外，pyinstaller-COPYING.txt |
| Chrome / Edge、本机字体 | 用户系统提供，包中不含浏览器和字体 |

[v0.1.1 Beta 便携版](https://github.com/Achilles-one/html-to-video/releases/tag/v0.1.1) 随 CPython 提供 `VCRUNTIME140.dll` 和 `VCRUNTIME140_1.dll`。使用或再分发前，请阅读包内 `licenses/Python.txt` 和 [Microsoft 组件适用条款](https://github.com/python/cpython/blob/v3.12.10/PC/crtlicense.txt)，并保留随附声明。

## FFmpeg 9.1 Essentials · Windows x64

Windows 标准版 ZIP 不含 FFmpeg。用户同意后程序从 [GyanD/codexffmpeg 固定资产](https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip) 取得上游原包。缓存保留 LICENSE、README.txt 和 bin/ffmpeg.exe。ffprobe 只用于测试。手动指定或 PATH 中的程序可能是其他版本。

- [构建方说明](https://www.gyan.dev/ffmpeg/builds/) 和[校验值入口](https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip.sha256)（入口随版本变更，应用固定以下摘要）。
- ZIP SHA-256 `b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd`
- ffmpeg.exe SHA-256 `ed8f66cb877087a96f5bbb40a2944f0e764f2ad8870d5cb647360d912e62bc07`
- ffprobe.exe SHA-256 `df0199f606faa88e9ad192732a7c3987acfb647663534c297772e17730611a08`
- 原包声明 GPLv3，静态链接，启用 --enable-gpl、--enable-version3、--enable-libx264。详见 licenses/FFmpeg-version.txt 和 FFmpeg-GPLv3.txt。[FFmpeg 授权说明](https://ffmpeg.org/legal.html)。
- 上游 README 指向 [FFmpeg 提交 74e4393595](https://github.com/FFmpeg/FFmpeg/commit/74e4393595)。仅此链接不能证明覆盖 x264、其他静态库、补丁和控制构建的脚本。公开附带二进制前，须核实完整对应源码、构建材料和各组件声明，并依据随附 GPLv3 第 6 节安排持续可用的获取方式。
