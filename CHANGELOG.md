# 更新日志

## 独立 Python 脚本（v0.1.1 补充附件）

- 批量预览和导出默认先尝试 Chrome，未安装或启动失败时自动使用 Edge。仍可通过 `--browser` 指定浏览器。
- 新增[独立 Python 示例](examples/python-script/README.md)，支持命令行和 Windows 批处理导出 PNG、MP4。[下载 Python 脚本版 ZIP](https://github.com/Achilles-one/html-to-video/releases/download/v0.1.1/HTML-to-Video-Python-Script.zip)。桌面版保持不变。

## v0.1.1 Beta

[下载 Windows x64 便携版](https://github.com/Achilles-one/html-to-video/releases/download/v0.1.1/HTML-to-Video-v0.1.1-Windows-x64.zip) · [SHA-256 校验文件](https://github.com/Achilles-one/html-to-video/releases/download/v0.1.1/HTML-to-Video-v0.1.1-Windows-x64.zip.sha256) · [发布说明](https://github.com/Achilles-one/html-to-video/releases/tag/v0.1.1)

- 统一为 HTML to Video（动态网页导出器），Windows x64 便携目录和版本化 ZIP。
- 增加首次导出时确认下载 FFmpeg、双重 SHA-256 校验、编码器检查和本地缓存复用。
- 采用左侧文件列表、右侧设置的双栏界面。按需打开独立浏览器查看动画，批量导出 MP4 时自动保存首帧 PNG，并显示每个文件的进度和错误详情。保留高级设置、复制日志和自定义帧率。默认隐藏浏览器。
- 允许零预运行，复用首帧，按绝对时间差推进。输出目录内暂存，成功后改名，重名自动编号。
- 加强网页联网限制，保留 Chromium 沙箱。新增动画计时、批量、取消、解压后真实编码测试和手动 Actions 工作流。

## v0.1.0

初版支持批量 HTML、PNG 预览、浏览器虚拟时钟逐帧渲染和外部 FFmpeg 编码。
