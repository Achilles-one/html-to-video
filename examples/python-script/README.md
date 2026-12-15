# 用 Python 把 HTML 动画导出为视频

适合想用命令行调整参数或批量处理文件的用户。脚本可以单独运行，无需安装桌面版。默认导出 1080 × 1440、30 FPS、3 秒的无声 H.264 MP4，并保存同尺寸的首帧 PNG。

## 下载与安装（Windows x64）

### 1. 找到脚本

- [下载 Python 脚本版 ZIP](https://github.com/Achilles-one/html-to-video/releases/download/v0.1.1/HTML-to-Video-Python-Script.zip)，右键选择「全部解压」，打开里面的 `python-script` 文件夹。
- 请认准 `HTML-to-Video-Python-Script.zip`。已有最新仓库源码时，可直接打开 `examples\python-script`。
- 确认能看到 `convert.py`、`requirements.txt` 和 `input`。脚本已写好，可以直接使用。请保留文件夹结构。

### 2. 安装 Python 和 Playwright

准备好 Chrome 或 Edge。安装 [Python 3.12（Windows 64 位）](https://www.python.org/downloads/windows/)，安装时勾选「Add python.exe to PATH」。在含有 `convert.py` 的文件夹地址栏输入 `cmd`，按回车。以下命令都在这个目录的命令提示符中运行。

```bat
python --version
```

看到 `Python 3.12.x` 后，逐行运行以下命令。若找不到 Python，请先检查安装选项并重新打开 CMD。如果有多个版本，也可用 `py -3.12 -m venv .venv` 代替第一行。

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

第二行会安装 Playwright 等依赖，首次安装需联网。脚本使用电脑上已有的 Chrome 或 Edge，无需再运行 `playwright install`。以后使用时无需重复安装或手动激活虚拟环境。

### 3. 配置 FFmpeg（仅导出 MP4 需要）

在 CMD 运行以下命令，若能看到名为 `libx264` 的编码器，就可以直接导出。

```bat
ffmpeg -hide_banner -encoders | findstr /i /c:" libx264 "
```

如果找不到命令或没有对应编码器，请按以下步骤操作。

1. 从 [FFmpeg 下载页](https://ffmpeg.org/download.html)的 Windows 区域选择 [gyan.dev 的 Windows 构建](https://www.gyan.dev/ffmpeg/builds/)，下载 `ffmpeg-release-essentials.zip`，解压到固定位置。
2. 找到 `ffmpeg.exe` 所在的 `bin` 文件夹，复制这个文件夹的完整路径。
3. 在 Windows 开始菜单搜索「编辑帐户的环境变量」，在用户变量中选中 `Path`，点击「编辑」→「新建」，粘贴路径并确认。保留原有条目。
4. 关闭旧 CMD，回到脚本目录重新打开 CMD，重复上面的检查。若仍有问题，运行 `where ffmpeg` 查看优先找到的版本。

## 第一次导出

将可信的 `.html` 或 `.htm` 文件放进 `input`，保留图片、字体和脚本的相对路径。脚本只批量处理这个目录顶层的网页。

双击「批量预览.bat」，打开 `output` 中的 PNG 检查构图。确认后双击「批量导出视频.bat」。脚本默认优先使用 Chrome，未安装或启动失败时自动尝试 Edge。只有 Edge 也可以直接双击运行。

如需固定使用某个浏览器，可在 CMD 中指定 `--browser chrome` 或 `--browser msedge`。手动指定后不会自动切换。例如，以下两条命令分别用 Edge 预览和导出。

```bat
.venv\Scripts\python.exe convert.py --browser msedge --preview
.venv\Scripts\python.exe convert.py --browser msedge
```

Playwright 按帧推进动画时间，只截取浏览器视口内的画面。若树顶或树底被裁掉，请调整网页布局或下方的视口宽高。默认先运行动画 1.2 秒，再截取 90 帧，由 FFmpeg 合成为 3 秒视频。实际导出可能需要更久。

在脚本旁的 `output` 中查看 `文件名.mp4` 和 `文件名-preview.png`。已有文件会保留，新视频和预览分别按重名情况追加编号。单个文件失败后继续处理其余文件，终端会显示错误。按 Ctrl+C 可中止。

脚本只输出 MP4 和 PNG。制作实况照片时，把 MP4 原文件传到手机，再用支持视频转实况的相册或应用转换。

## 命令行示例

在同一个目录打开 CMD。省略文件名即可处理整个 input，也可以传入多个用空格分隔的路径。

```bat
REM 用 Edge 预览单个文件
.venv\Scripts\python.exe convert.py "input\动画.html" --browser msedge --preview

REM 竖屏 1080 × 1920，自动选择浏览器，从动画开始处导出 5 秒
.venv\Scripts\python.exe convert.py --width 540 --height 960 --dpr 2 --fps 30 --seconds 5 --warmup 0
```

| 参数 | 默认值 | 含义 |
| --- | --- | --- |
| `--width`、`--height` | 540、720 | 网页视口宽高，单位为 CSS 像素 |
| `--dpr` | 2 | 正整数倍率，乘以视口宽高得到输出尺寸 |
| `--fps` | 30 | 每秒 1–60 帧，取整数 |
| `--seconds` | 3 | 导出 0.1–30 秒，按整帧取近似值 |
| `--warmup` | 1.2 | 截图前先让动画运行 0–30 秒 |

输出宽高均须为偶数，单边最多 4096 像素，总像素最多 4096 × 2160。脚本先保存临时 PNG 序列再编码，长视频需要预留磁盘空间。

脚本使用独立的浏览器沙箱会话，限制网页联网。若画面缺少网络字体或图片，请先把资源保存到本地并修改网页引用。只运行可信网页。优先使用由 JavaScript 驱动的动画，原生 CSS 动画、WebGL 和媒体播放可能无法与虚拟时钟同步。

自有代码采用 [MIT 许可证](https://github.com/Achilles-one/html-to-video/blob/main/LICENSE)。Python、浏览器和 FFmpeg 等依赖需另行安装，详见[第三方说明](https://github.com/Achilles-one/html-to-video/blob/main/THIRD_PARTY.md)。
