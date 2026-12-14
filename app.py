from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from encoder import CACHE, ffmpeg_path, prepare
from engine import Cancelled, Settings, render, view_html
from studio import GREEN, RED
from workspace_ui import Workspace

VERSION = "0.1.1"


class App(Workspace):
    def __init__(self, root):
        self.root = root
        root.title("HTML to Video · 动态网页导出器 v" + VERSION + " Beta")
        self.closing = False

        self.files = []
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.worker = None
        self.out = tk.StringVar(value=str(Path.home() / "Videos" / "HTML to Video"))
        self.encoder = tk.StringVar()
        self.ratio = tk.StringVar(value="3:4")
        self.width = tk.StringVar(value="1080")
        self.height = tk.StringVar(value="1440")
        self.fps = tk.StringVar(value="30")
        self.seconds = tk.StringVar(value="3")
        self.warmup = tk.StringVar(value="1.2")
        self.browser = tk.StringVar(value="自动")
        self.headed = tk.BooleanVar(value=False)
        self.offline = tk.BooleanVar(value=True)
        self.viewer_stop = threading.Event()
        self.viewer_thread = None
        self.viewing = None
        self.pending_view = None
        self.auto_ratio = False
        self.layout()
        for var in (self.width, self.height):
            var.trace_add("write", self.custom_size)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(75, self.poll)

    def detect(self, *_):
        try:
            custom = self.encoder.get().strip()
            text = (
                "路径无效"
                if custom and not Path(custom).is_file()
                else "已找到 FFmpeg"
                if ffmpeg_path(custom)
                else "首次导出时可下载 FFmpeg"
            )
        except (ValueError, OSError, RuntimeError):
            text = "路径无效"
        self.encoder_status.configure(text=text)

    def logs(self):
        self.log_window.deiconify()
        self.log_window.lift()

    def custom_size(self, *_):
        if not self.auto_ratio:
            self.ratio.set("自定义")

    def add(self):
        if self.worker:
            return
        self.hide_tip()
        paths = filedialog.askopenfilenames(filetypes=[("HTML", "*.html *.htm")])
        seen = {os.path.normcase(os.path.abspath(f)) for f in self.files}
        for f in paths:
            key = os.path.normcase(os.path.abspath(f))
            if key not in seen and Path(f).suffix.lower() in (".html", ".htm"):
                self.files.append(f)
                seen.add(key)
        if paths:
            self.update_files()

    def remove(self, index):
        if self.worker:
            return
        path = self.files.pop(index)
        if self.pending_view and path == self.pending_view[0]:
            self.pending_view = None
        if self.viewing == path:
            self.viewer_stop.set()
        self.update_files()

    def clear(self):
        if self.worker:
            return
        self.files.clear()
        self.pending_view = None
        self.viewer_stop.set()
        self.update_files()

    def browser_channel(self):
        return {"自动": "auto", "Chrome": "chrome", "Edge": "msedge"}[
            self.browser.get()
        ]

    def view(self, path):
        if self.worker or self.tasks or self.closing:
            return
        self.hide_tip()
        if self.viewing == path and self.viewer_thread:
            self.pending_view = None
            self.viewer_stop.set()
            return
        if not messagebox.askokcancel(
            "查看本地网页",
            f"{Path(path).name}\n\n网页可以运行 JavaScript，请仅打开可信文件。将使用独立浏览器窗口，"
            + ("限制网页联网。" if self.offline.get() else "当前允许网页联网。"),
        ):
            return
        self.pending_view = (
            path,
            Settings(browser=self.browser_channel(), offline=self.offline.get()),
        )
        if self.viewer_thread:
            self.viewer_stop.set()
        else:
            self.open_pending()

    def open_pending(self):
        path, settings = self.pending_view
        self.pending_view = None
        self.viewer_stop.clear()
        self.viewing = path
        self.status.configure(text="正在打开独立浏览器…")
        self.view_buttons()

        def run():
            send = self.events.put
            error = None
            try:
                view_html(
                    path,
                    settings,
                    self.viewer_stop,
                    report=lambda _, msg: send(("viewer_log", None, msg)),
                    ready=lambda _: send(("viewer_open", None, path)),
                )
            except Exception as exc:
                error = str(exc)
            finally:
                send(("viewer_done", None, error))

        self.viewer_thread = threading.Thread(target=run)
        self.viewer_thread.start()

    def view_buttons(self):
        for row in self.rows:
            row.view.text = (
                "关闭窗口"
                if self.viewing and row.path == Path(self.viewing)
                else "查看网页 ↗"
            )
            row.view.draw()

    def viewer_event(self, kind, data):
        if kind == "viewer_log":
            self.record(data)
        elif kind == "viewer_open":
            if not self.worker:
                self.status.configure(text=f"正在查看  {Path(data).name}")
        elif kind == "viewer_done":
            self.viewer_thread = None
            self.viewing = None
            self.view_buttons()
            if self.closing:
                return
            if self.pending_view:
                self.open_pending()
            elif not self.worker and not self.tasks:
                self.status.configure(text="网页查看失败" if data else "就绪")
                if data:
                    self.record(data)
                    messagebox.showerror("无法查看网页", data[:1600])

    def chooseout(self):
        p = filedialog.askdirectory()
        self.out.set(p) if p else None

    def chooseff(self):
        p = filedialog.askopenfilename(
            filetypes=[("FFmpeg executable", "ffmpeg.exe"), ("All files", "*")]
        )
        self.encoder.set(p) if p else None

    def preset(self, *_):
        dims = {
            "3:4": (1080, 1440),
            "9:16": (1080, 1920),
            "1:1": (1080, 1080),
            "16:9": (1920, 1080),
        }.get(self.ratio.get())
        if dims:
            self.auto_ratio = True
            self.width.set(str(dims[0]))
            self.height.set(str(dims[1]))
            self.auto_ratio = False

    def copy_log(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log.get("1.0", "end-1c"))

    def openout(self):
        try:
            p = Path(self.out.get().strip())
            if not p.is_absolute():
                raise ValueError("请选择完整的输出目录路径。")
            p.mkdir(parents=True, exist_ok=True)
            if sys.platform == "win32":
                os.startfile(str(p))
            else:
                subprocess.Popen(["xdg-open", str(p)])
        except Exception as e:
            messagebox.showerror("无法打开目录", str(e))

    def start(self):
        if self.worker or self.tasks:
            return
        if not self.files:
            messagebox.showwarning("请选择文件", "先添加 HTML 文件。")
            return
        try:
            w, h = int(self.width.get()), int(self.height.get())
            dpr = 2 if w % 4 == 0 and h % 4 == 0 else 1
            s = Settings(
                w // dpr,
                h // dpr,
                dpr,
                int(self.fps.get()),
                float(self.seconds.get()),
                float(self.warmup.get()),
                self.browser_channel(),
                self.headed.get(),
                self.offline.get(),
            )
            s.validate()
            ff = self.encoder.get().strip()
            out = self.out.get().strip()
            if not out:
                raise ValueError("请选择输出目录")
            if not Path(out).is_absolute():
                raise ValueError("请选择完整的输出目录路径。")
            if ff and not Path(ff).is_file():
                raise ValueError("指定的编码器不存在，请清空路径以自动检测。")
            download = not ffmpeg_path(ff)
        except ValueError as e:
            messagebox.showerror(
                "设置有误",
                "宽高和帧率请填整数，时长和预运行请填数字。"
                if str(e).isascii()
                else str(e),
            )
            return
        except Exception as e:
            messagebox.showerror("设置有误", str(e))
            return
        if not messagebox.askokcancel(
            "运行本地网页",
            "HTML 包含可执行 JavaScript。请仅运行可信文件。本工具使用独立浏览器上下文，不是恶意代码分析沙箱。继续？",
        ):
            return
        if download and not messagebox.askyesno(
            "下载视频编码器？",
            "从 GitHub 的 GyanD/codexffmpeg 下载 FFmpeg 9.1 Essentials（约 119 MB，GPLv3）并校验 SHA-256，保存到本机用户目录。仅下载组件，不发送网页。也可取消后在高级设置中指定 ffmpeg.exe。",
        ):
            return
        self.jobs = list(self.files)
        self.pending_view = None
        self.viewer_stop.set()
        self.stop.clear()
        self.failures = {}
        self.completed = {}
        self.worker = threading.Thread(
            target=self.work, args=(self.jobs, out, s, ff, download)
        )
        self.queue_view()
        self.status.configure(text="正在准备…")
        self.activity.configure(text="正在准备…")
        self.worker.start()

    def work(self, files, out, s, ff, download=False):
        send = self.events.put
        try:
            if download:

                def check():
                    if self.stop.is_set():
                        raise Cancelled()

                prepare(CACHE, check, lambda _, m: send(("download", None, m)))
            for i, f in enumerate(files):
                if self.stop.is_set():
                    break
                send(("begin", i, None))
                try:
                    _, video = render(
                        f,
                        out,
                        s,
                        ffmpeg=ff,
                        report=lambda frac, msg, i=i: send(
                            ("progress", i, (frac, msg))
                        ),
                        cancel=self.stop,
                    )
                    send(("success", i, video))
                except Cancelled:
                    break
                except Exception as e:
                    send(("error", i, str(e)))
        except Cancelled:
            pass
        except Exception as e:
            for i in range(len(files)):
                send(("error", i, f"下载未完成。{e}"))
        finally:
            send(("done", None, None))

    def cancel(self):
        self.stop.set()
        self.status.configure(text="正在取消，等待资源清理…")
        self.export.enable(False)

    def record(self, msg):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        if int(self.log.index("end").split(".")[0]) > 2000:
            self.log.delete("1.0", "201.0")
        self.log.configure(state="disabled")

    def inspect_row(self, i):
        if i in self.failures:
            messagebox.showerror(Path(self.jobs[i]).name, self.failures[i][:2000])

    def update_total(self, amount):
        if self.tasks:
            percent = 100 * amount / len(self.jobs)
            self.progress["value"] = percent
            self.percent.configure(text=f"{int(percent)}%")

    def handle(self, kind, i, data):
        if kind.startswith("viewer_"):
            self.viewer_event(kind, data)
        elif kind == "begin":
            self.record(f"开始处理 {self.jobs[i]}")
            self.status.configure(text="正在导出 MP4")
            self.position.configure(
                text=f"正在导出第 {i + 1} 个文件，共 {len(self.jobs)} 个"
            )
            self.activity.configure(text="正在加载网页…")
            if self.tasks:
                self.row_state(i, "0%", True)
        elif kind == "download":
            self.record(data)
            self.activity.configure(text=data)
            self.status.configure(text="正在下载 FFmpeg…")
        elif kind == "progress":
            frac, msg = data
            self.record(msg)
            if frac is not None and self.tasks:
                self.update_total(i + frac)
                label, bar = self.rows[i].label, self.rows[i].bar
                label.configure(text=f"{int(frac * 100)}%")
                bar["value"] = frac * 100
                if frac > 0:
                    self.activity.configure(
                        text="正在" + msg
                        if msg.startswith("渲染第")
                        else msg
                        if frac < 1
                        else "已完成"
                    )
        elif kind in ("error", "success"):
            failed = kind == "error"
            if failed:
                self.failures[i] = data
            else:
                self.completed[i] = data
            self.record(f"失败：{self.jobs[i]}\n{data}" if failed else f"已完成 {data}")
            if self.tasks:
                self.row_state(i, "失败 · 详情" if failed else "✓ 已完成", error=failed)
            self.update_total(i + 1)
        elif kind == "done":
            self.finish()

    def finish(self):
        self.worker = None
        if self.closing:
            return
        count = len(self.completed)
        errors = len(self.failures)
        cancelled = self.stop.is_set() and count + errors < len(self.jobs)
        self.detect()
        for i in range(len(self.jobs)):
            if i not in self.completed and i not in self.failures:
                self.row_state(i, "已取消")
        self.total_label.configure(text="已处理")
        text = (
            f"成功 {count} 个，失败 {errors} 个" if errors else f"已完成 {count} 个文件"
        )
        if cancelled:
            text = f"已取消   ·   {text}"
        self.position.configure(text=text)
        self.activity.configure(
            text="点击失败项查看详情"
            if errors
            else "已取消"
            if cancelled
            else "文件已保存，可打开目录查看"
        )
        self.dot.configure(fg=RED if errors else GREEN)
        self.status.configure(text=text)
        self.export.command = self.update_files
        self.export.text = "返回导出设置"
        self.export.enable(True)
        self.add_btn.enable(True)

    def poll(self):
        try:
            while True:
                self.handle(*self.events.get_nowait())
        except queue.Empty:
            pass
        if self.closing and self.worker is None and self.viewer_thread is None:
            self.root.destroy()
            return
        self.root.after(75, self.poll)

    def close(self):
        if self.worker and not messagebox.askyesno("正在处理", "取消任务并关闭窗口？"):
            return
        self.hide_tip()
        self.closing = True
        self.pending_view = None
        self.viewer_stop.set()
        self.stop.set()
        if not self.worker and not self.viewer_thread:
            self.root.destroy()
        else:
            self.root.withdraw()


if __name__ == "__main__":
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.SetProcessDPIAware()
    if len(sys.argv) == 4 and sys.argv[1] in ("--smoke-test", "--preview-test"):
        # Windows packaging verification: no GUI interaction, real browser & encoder.
        import traceback

        target = Path(sys.argv[3])
        target.mkdir(parents=True, exist_ok=True)
        log = target / "smoke.log"
        try:
            with log.open("w", encoding="utf-8") as f:
                root = tk.Tk()
                root.withdraw()
                App(root)
                root.update_idletasks()
                root.destroy()
                if sys.argv[1] == "--preview-test":
                    stop = threading.Event()

                    def verify_window(page):
                        page.wait_for_load_state("domcontentloaded", timeout=15000)
                        if page.viewport_size is not None:
                            raise RuntimeError("查看窗口使用了导出视口")
                        f.write("Viewer: visible, native viewport\n")
                        stop.set()

                    view_html(sys.argv[2], Settings(), stop, ready=verify_window)
                    if not stop.is_set():
                        raise RuntimeError("查看窗口未完成测试")
                render(
                    sys.argv[2],
                    target,
                    Settings(),
                    preview_only=sys.argv[1] == "--preview-test",
                    report=lambda _, m: f.write(m + "\n"),
                )
                f.write("PASS\n")
            sys.exit(0)
        except Exception:
            with log.open("a", encoding="utf-8") as f:
                traceback.print_exc(file=f)
            sys.exit(1)
    root = tk.Tk()
    App(root)
    root.mainloop()
