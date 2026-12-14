"""Local HTML -> PNG / H.264 MP4. Derived from the original convert.py."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

from encoder import Cancelled, checked_encoder
from encoder import ffmpeg_path as ffmpeg_path


@dataclass(frozen=True)
class Settings:
    width: int = 540
    height: int = 720
    dpr: int = 2
    fps: int = 30
    seconds: float = 3
    warmup: float = 1.2
    browser: str = "auto"
    headed: bool = False
    offline: bool = True
    crf: int = 16

    def validate(self):
        if not (
            1 <= self.width <= 4096 and 1 <= self.height <= 4096 and 1 <= self.dpr <= 4
        ):
            raise ValueError("宽高须为正整数，单边最多 4096 像素")
        w, h = self.width * self.dpr, self.height * self.dpr
        if w % 2 or h % 2 or max(w, h) > 4096 or w * h > 4096 * 2160:
            raise ValueError("宽高须为偶数，单边最多 4096，总像素不超过 4096×2160")
        if not (
            1 <= self.fps <= 60
            and 0.1 <= self.seconds <= 30
            and 0 <= self.warmup <= 30
            and 0 <= self.crf <= 51
        ):
            raise ValueError("帧率 1–60，时长 0.1–30 秒，预运行 0–30 秒，CRF 0–51")
        if self.browser not in ("auto", "chrome", "msedge"):
            raise ValueError("请选自动、Chrome 或 Edge")


def unique_path(out, stem, suffix):
    p = out / (stem + suffix)
    i = 2
    while p.exists():
        p = out / (f"{stem}-{i}" + suffix)
        i += 1
    return p


def publish(source, out, stem, suffix):
    # Windows rename fails atomically on collision, even across app instances.
    while True:
        dest = unique_path(out, stem, suffix)
        try:
            if os.name == "nt":
                source.rename(dest)
            else:
                os.link(source, dest)
            return dest
        except FileExistsError:
            continue


@contextmanager
def browser_page(s, report, executable_path=None, viewing=False):
    """Use a fresh, sandboxed browser session for either mode."""
    with sync_playwright() as p:
        channels = ["chrome", "msedge"] if s.browser == "auto" else [s.browser]
        browser = None
        errors = []
        for channel in channels:
            try:
                args = {
                    "headless": False if viewing else not s.headed,
                    "chromium_sandbox": True,
                    "timeout": 15000,
                }
                if executable_path:
                    args["executable_path"] = executable_path
                else:
                    args["channel"] = channel
                browser = p.chromium.launch(**args)
                report(0, f"浏览器 {channel} {browser.version}")
                break
            except Exception as e:
                errors.append(f"{channel}: {e}")
        if browser is None:
            raise RuntimeError(
                "无法启动浏览器，请安装或更新 Chrome / Edge，或切换浏览器。\n"
                + "\n".join(errors)
            )
        try:
            layout = (
                {"no_viewport": True}
                if viewing
                else {
                    "viewport": {"width": s.width, "height": s.height},
                    "device_scale_factor": s.dpr,
                }
            )
            ctx = browser.new_context(
                **layout,
                reduced_motion="no-preference",
                service_workers="block",
                accept_downloads=False,
                offline=s.offline,
            )
            if s.offline:
                ctx.route(
                    "**/*",
                    lambda route: (
                        route.abort()
                        if route.request.url.startswith(
                            ("http:", "https:", "ws:", "wss:")
                        )
                        else route.continue_()
                    ),
                )
                ctx.route_web_socket("**/*", lambda ws: ws.close())
            page = ctx.new_page()
            page.on("pageerror", lambda e: report(None, f"网页脚本警告： {e}"))
            page.on("dialog", lambda d: d.dismiss())
            yield page
        finally:
            browser.close()


def view_html(html, settings, stop, report=lambda *_: None, ready=lambda page: None):
    """Run a visible, real-time webpage on its own Playwright thread."""
    from playwright.sync_api import Error

    path = Path(html).resolve()
    if (
        path.suffix.lower() not in (".html", ".htm")
        or not path.is_file()
        or not path.stat().st_size
    ):
        raise ValueError("文件不存在或为空，请重新选择 HTML 文件。")
    if stop.is_set():
        return
    try:
        with browser_page(settings, report, viewing=True) as page:
            if stop.is_set():
                return
            page.on("popup", lambda popup: popup.close())
            try:
                page.goto(path.as_uri(), wait_until="commit", timeout=15000)
                ready(page)
                # Pump browser events while waiting for either window to close.
                while not stop.is_set() and not page.is_closed():
                    page.wait_for_timeout(150)
            except Error:
                if not (stop.is_set() or page.is_closed()):
                    raise
    except Error as exc:
        if not stop.is_set():
            raise RuntimeError(f"网页查看失败，请检查文件或浏览器。{exc}") from exc


def render(*args, **kwargs):
    from playwright.sync_api import Error

    try:
        return _render(*args, **kwargs)
    except Error as exc:
        raise RuntimeError(f"浏览器渲染失败或超时，请检查网页和浏览器。{exc}") from exc
    except OSError as exc:
        raise RuntimeError(
            f"文件操作失败，请检查路径、读写权限和磁盘空间。{exc}"
        ) from exc


def _render(
    html,
    out,
    settings=Settings(),
    preview_only=False,
    ffmpeg="",
    report=lambda *_: None,
    cancel=None,
    executable_path=None,
):
    s = settings
    s.validate()
    html = Path(html).resolve()
    out = Path(out).resolve()
    if not html.is_file() or html.suffix.lower() not in (".html", ".htm"):
        raise ValueError("请选择存在的 HTML 或 HTM 文件")
    out.mkdir(parents=True, exist_ok=True)
    if not html.stat().st_size:
        raise ValueError("网页文件为空。")
    if not preview_only:
        encoder = checked_encoder(ffmpeg)
        report(None, f"FFmpeg: {encoder}")
    cancel = cancel or threading.Event()

    def check():
        if cancel.is_set():
            raise Cancelled("已取消")

    count = max(1, round(s.seconds * s.fps))
    with tempfile.TemporaryDirectory(prefix=".html-video-", dir=out) as td:
        tmp = Path(td)
        check()
        with browser_page(s, report, executable_path) as page:
            base = datetime(2025, 1, 1, tzinfo=timezone.utc)
            page.clock.install(time=base)
            page.clock.pause_at(base + timedelta(seconds=2))
            check()
            page.goto(html.as_uri(), wait_until="load", timeout=30000)
            page.evaluate("document.fonts.ready.then(()=>true)")
            remaining = round(s.warmup * 1000)
            while remaining:
                check()
                step = min(250, remaining)
                page.clock.run_for(step)
                remaining -= step
            check()
            first = tmp / "frame_00000.png"
            page.screenshot(path=str(first), scale="device", timeout=15000)
            check()
            shutil.copyfile(first, tmp / "preview.png")
            preview = publish(tmp / "preview.png", out, html.stem, "-preview.png")
            report(0, f"预览已保存到 {preview}")
            if preview_only:
                return preview, None
            estimate = first.stat().st_size * count
            report(None, f"按首帧估算临时空间约 {estimate / 1048576:.1f} MB")
            for i in range(1, count):
                check()
                if i % 10 == 1 and shutil.disk_usage(tmp).free < 32 * 1024**2:
                    raise RuntimeError("磁盘剩余不足 32 MB，请更换输出目录。")
                # Absolute time offsets avoid accumulating millisecond rounding errors.
                page.clock.run_for(
                    round(i * 1000 / s.fps) - round((i - 1) * 1000 / s.fps)
                )
                page.screenshot(
                    path=str(tmp / f"frame_{i:05d}.png"),
                    scale="device",
                    timeout=15000,
                )
                report((i + 1) / count * 0.9, f"渲染第 {i + 1} / {count} 帧")
        check()
        report(0.91, "正在编码 MP4…")
        partial = tmp / "encoded.mp4"
        cmd = [
            encoder,
            "-nostdin",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-framerate",
            str(s.fps),
            "-i",
            "frame_%05d.png",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(s.crf),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-an",
            "encoded.mp4",
        ]
        with (tmp / "ffmpeg.log").open("w+b") as log:
            proc = subprocess.Popen(
                cmd,
                cwd=tmp,
                stdout=log,
                stderr=log,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            try:
                while proc.poll() is None:
                    if cancel.wait(0.1):
                        raise Cancelled("已取消")
                if proc.returncode:
                    log.seek(0)
                    raise RuntimeError(
                        "FFmpeg 编码失败，请检查磁盘空间及编码器。"
                        + log.read().decode(errors="replace")[-4000:]
                    )
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
        check()
        video = publish(partial, out, html.stem, ".mp4")
        report(1, f"视频已保存到 {video}")
    return preview, video
