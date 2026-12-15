"""将可信的本地 HTML 动画导出为 PNG 预览和无声 MP4。"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"


def publish(source, stem, suffix):
    # 临时文件和成品位于同一卷。并发导出同名文件时也不覆盖。
    index = 1
    while True:
        name = stem if index == 1 else f"{stem}-{index}"
        target = OUTPUT / (name + suffix)
        try:
            if os.name == "nt":
                source.rename(target)
            else:
                os.link(source, target)
            print(f"已保存 {target}")
            return
        except FileExistsError:
            index += 1


def launch_browser(chromium, choice):
    channels = ("chrome", "msedge") if choice == "auto" else (choice,)
    names = {"chrome": "Chrome", "msedge": "Edge"}
    errors = []
    for channel in channels:
        try:
            return chromium.launch(channel=channel, chromium_sandbox=True, timeout=15000)
        except Error as exc:
            reason = (str(exc) or "启动失败").splitlines()[0]
            errors.append(f"{names[channel]}：{reason}")
            if choice == "auto" and channel == "chrome":
                print("Chrome 未安装或无法启动，正在尝试 Edge。", flush=True)
    target = "Chrome 或 Edge" if choice == "auto" else names[choice]
    raise RuntimeError(f"无法启动浏览器，请安装或更新 {target}。\n" + "\n".join(errors))


def capture(html, tmp, args, frames):
    with sync_playwright() as p:
        browser = launch_browser(p.chromium, args.browser)
        try:
            context = browser.new_context(
                viewport={"width": args.width, "height": args.height},
                device_scale_factor=args.dpr,
                reduced_motion="no-preference",
                service_workers="block",
                accept_downloads=False,
                offline=True,
            )
            context.route("**/*", lambda r: r.abort() if r.request.url.startswith(
                ("http:", "https:")) else r.continue_())
            context.route_web_socket("**/*", lambda ws: ws.close())
            page = context.new_page()
            base = datetime.now(timezone.utc)
            page.clock.install(time=base)
            page.clock.pause_at(base + timedelta(seconds=2))
            page.goto(html.as_uri(), wait_until="load")
            page.evaluate("document.fonts.ready.then(() => true)")
            if args.warmup:
                page.clock.run_for(round(args.warmup * 1000))

            # 按目标帧序号计算时间，避免每帧取整带来的累计误差。
            previous = 0
            for i in range(frames):
                current = round(i * 1000 / args.fps)
                if i:
                    page.clock.run_for(current - previous)
                previous = current
                frame = tmp / f"frame_{i:04d}.png"
                page.screenshot(path=frame, scale="device")
                if i == 0:
                    shutil.copyfile(frame, tmp / "preview.png")
                if (i + 1) % 10 == 0 or i + 1 == frames:
                    print(f"截图 {i + 1}/{frames}", flush=True)
        finally:
            browser.close()


def convert(html, args, ffmpeg):
    if not html.is_file() or html.suffix.lower() not in (".html", ".htm"):
        raise ValueError("请指定存在的 .html 或 .htm 文件")
    frames = 1 if args.preview else max(1, round(args.fps * args.seconds))
    with tempfile.TemporaryDirectory(dir=OUTPUT, prefix=".html-video-") as folder:
        tmp = Path(folder)
        capture(html, tmp, args, frames)
        if not args.preview:
            subprocess.run([
                ffmpeg, "-nostdin", "-v", "error", "-n", "-framerate", str(args.fps),
                "-start_number", "0", "-i", str(tmp / "frame_%04d.png"),
                "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", "video.mp4",
            ], cwd=tmp, check=True)
            publish(tmp / "video.mp4", html.stem, ".mp4")
        publish(tmp / "preview.png", html.stem, "-preview.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", nargs="*", type=Path, help="默认处理 input 目录")
    parser.add_argument("--preview", action="store_true", help="只保存首帧 PNG")
    parser.add_argument(
        "--browser", choices=["auto", "chrome", "msedge"], default="auto",
        help="默认先尝试 Chrome，启动失败时自动使用 Edge",
    )
    parser.add_argument("--width", type=int, default=540)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--dpr", type=int, default=2)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--seconds", type=float, default=3)
    parser.add_argument("--warmup", type=float, default=1.2)
    args = parser.parse_args()
    w, h = args.width * args.dpr, args.height * args.dpr
    if min(args.width, args.height, args.dpr) <= 0 or w % 2 or h % 2:
        parser.error("宽、高、DPR 须为正整数，输出宽高须为偶数")
    if max(w, h) > 4096 or w * h > 4096 * 2160:
        parser.error("单边最多 4096 像素，总像素最多 4096 × 2160")
    if not (1 <= args.fps <= 60 and 0.1 <= args.seconds <= 30 and 0 <= args.warmup <= 30):
        parser.error("帧率 1–60，时长 0.1–30 秒，预运行 0–30 秒")
    files = args.html or sorted(
        f for f in (ROOT / "input").glob("*")
        if f.is_file() and f.suffix.lower() in (".html", ".htm")
    )
    if not files:
        parser.error("请将可信的 HTML 文件放进 input 文件夹")
    ffmpeg = shutil.which("ffmpeg")
    if not args.preview and not ffmpeg:
        parser.error("找不到 FFmpeg，请加入 PATH 后重新打开终端")
    OUTPUT.mkdir(exist_ok=True)
    failed = False
    for file in files:
        try:
            convert(file.resolve(), args, ffmpeg)
        except Exception as error:
            print(f"{file} 导出失败，{error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
