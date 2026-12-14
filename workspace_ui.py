"""Layout for the two states of the desktop workspace."""

import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk

from studio import (
    DARK,
    GREEN,
    INK,
    LINE,
    MINT,
    MUTED,
    RED,
    WHITE,
    ScrollArea,
    Theme,
)


class Workspace:
    def layout(self):
        root = self.root
        self.ui = u = Theme(root)
        px = u.px
        root.minsize(px(790), px(480))
        root.geometry(
            f"{min(px(988), root.winfo_screenwidth() - 32)}x{min(px(698), root.winfo_screenheight() - 90)}"
        )
        footer = tk.Frame(root, bg="#f6faf7", padx=px(20), pady=px(10))
        footer.pack(side="bottom", fill="x")
        tk.Frame(root, height=1, bg=LINE).pack(side="bottom", fill="x")
        self.dot = u.label(footer, "●", 14, GREEN)
        self.dot.pack(side="left", padx=(0, px(8)))
        u.button(footer, "查看日志", self.logs, 78, "plain", 26, 14).pack(side="right")
        self.status = u.label(footer, "就绪", 14, anchor="w", width=1)
        self.status.pack(side="left", fill="x", expand=True)
        body = tk.Frame(root, bg=WHITE)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=46, uniform="panels")
        body.columnconfigure(1, weight=54, uniform="panels")
        body.rowconfigure(0, weight=1)
        left = tk.Frame(body, bg=MINT, padx=px(22), pady=px(20))
        left.grid(row=0, column=0, sticky="nsew")
        self.right = tk.Frame(body, bg=WHITE, padx=px(25), pady=px(20))
        self.right.grid(row=0, column=1, sticky="nsew")
        top = tk.Frame(left, bg=MINT)
        top.pack(fill="x")
        self.add_btn = u.button(top, "＋ 添加", self.add, 88)
        self.add_btn.pack(side="right", padx=(px(9), 0))
        u.label(top, "网页文件", 26, DARK, True).pack(anchor="w", pady=(px(3), 0))
        self.count = u.label(left, "0 个文件", 14, MUTED)
        self.count.pack(anchor="w", pady=(px(2), px(15)))
        self.tools = tk.Frame(left, bg=MINT)
        self.tools.pack(side="bottom", fill="x", pady=(px(15), 0))
        self.clear_btn = u.button(self.tools, "清空列表", self.clear, 80, "plain")
        self.clear_btn.pack(side="left")
        self.totals = tk.Frame(left, bg=MINT)
        line = tk.Frame(self.totals, bg=MINT)
        line.pack(fill="x", pady=px(8))
        self.total_label = u.label(line, "总进度", 17, DARK, True)
        self.total_label.pack(side="left")
        self.percent = u.label(line, "0%", 19, GREEN, True)
        self.percent.pack(side="right")
        self.progress = ttk.Progressbar(self.totals, maximum=100)
        self.progress.pack(fill="x")
        self.position = u.label(self.totals, "", 14, MUTED)
        self.position.pack(anchor="w", pady=px(10))
        self.activity = u.label(self.totals, "", 15, INK, anchor="w", width=1)
        self.activity.pack(fill="x", pady=(px(12), px(6)))
        self.queue_area = ScrollArea(left, MINT)
        self.queue_area.pack(fill="both", expand=True)
        self.rows = []
        self.tooltip = None
        self.tip_timer = None
        self.settings = tk.Frame(self.right, bg=WHITE)
        self.settings.pack(fill="both", expand=True)
        self.build_settings()
        self.log_window = tk.Toplevel(root)
        self.log_window.withdraw()
        self.log_window.title("运行日志 · HTML to Video")
        self.log_window.geometry(f"{px(680)}x{px(400)}")
        self.log_window.configure(bg=WHITE)
        self.log_window.protocol("WM_DELETE_WINDOW", self.log_window.withdraw)
        self.log_window.bind("<Escape>", lambda _: self.log_window.withdraw())
        u.button(self.log_window, "复制日志", self.copy_log).pack(
            side="bottom", anchor="e", padx=12, pady=10
        )
        self.log = tk.Text(
            self.log_window,
            wrap="word",
            state="disabled",
            font=u.font(13),
            relief="flat",
            padx=12,
            pady=12,
        )
        self.log.pack(fill="both", expand=True)

        self.root.bind("<MouseWheel>", self.scroll)
        self.update_files()

    def scroll(self, event):
        if event.widget.winfo_toplevel() != self.root:
            return
        area = self.queue_area if event.x_root < self.right.winfo_rootx() else self.form
        if area.bar.winfo_manager():
            area.canvas.yview_scroll(-int(event.delta / 120), "units")

    def build_settings(self):
        u = self.ui
        px = u.px
        box = self.settings
        u.label(box, "导出设置", 26, DARK, True).pack(anchor="w", pady=(px(3), px(14)))
        self.export = u.button(
            box,
            "⇧   导出 MP4",
            self.start,
            kind="primary",
            height=54,
            size=19,
        )
        self.export.pack(side="bottom", fill="x", pady=(px(17), 0))
        path = tk.Frame(box, bg=WHITE)
        path.pack(side="bottom", fill="x", pady=(px(17), 0))
        self.browse = u.button(path, "浏览", self.chooseout, 86)
        self.browse.pack(side="right", padx=(px(7), 0))
        u.label(path, "输出位置", 15, INK, True).pack(side="left", padx=(0, px(14)))
        self.output = ttk.Entry(path, textvariable=self.out, font=u.font(14), width=8)
        self.output.pack(fill="x", expand=True, side="left")
        self.output.xview_moveto(1)
        tk.Frame(box, bg=LINE, height=1).pack(side="bottom", fill="x")
        self.form = ScrollArea(box)
        self.form.pack(fill="both", expand=True)
        main = self.form.content

        def row(parent, title):
            frame = tk.Frame(parent, bg=WHITE)
            frame.pack(fill="x", pady=px(16 if parent == main else 8))
            u.label(frame, title, 15, INK, True, anchor="w", width=8).pack(side="left")
            return frame

        def number(parent, var, lo, hi, step=1):
            item = ttk.Spinbox(
                parent,
                textvariable=var,
                from_=lo,
                to=hi,
                increment=step,
                width=4,
                font=u.font(16),
            )
            item.pack(side="left", fill="x", expand=True)
            item.bind("<MouseWheel>", lambda _: "break")
            return item

        def unit(parent, text):
            u.label(parent, text, 15, MUTED).pack(side="left", padx=px(9))

        ratios = row(main, "画面比例")
        self.options = {}
        for value in ("3:4", "9:16", "1:1", "16:9", "自定义"):
            btn = u.button(
                ratios,
                value,
                lambda v=value: self.select_ratio(v),
                48,
                "choice",
                38,
                14,
            )
            btn.pack(side="left", fill="x", expand=True, padx=1)
            self.options[value] = btn
        self.ratio.trace_add("write", self.highlight)
        self.highlight()
        size = row(main, "分辨率")
        number(size, self.width, 2, 4096, 2)
        unit(size, "×")
        number(size, self.height, 2, 4096, 2)
        unit(size, "px")
        speed = row(main, "帧率")
        number(speed, self.fps, 1, 60)
        unit(speed, "FPS")
        u.label(speed, "时长", 15, INK, True).pack(side="left", padx=px(12))
        number(speed, self.seconds, 0.1, 30, 0.1)
        unit(speed, "秒")
        warm = row(main, "预运行")
        number(warm, self.warmup, 0, 30, 0.1)
        unit(warm, "秒")
        tk.Frame(warm, bg=WHITE, width=px(155)).pack(side="left", fill="x", expand=True)
        self.more = u.button(main, "﹀  高级设置", self.toggle, 114, "plain")
        self.more.pack(anchor="w", pady=px(10))
        self.extra = tk.Frame(main, bg=WHITE)
        browser = row(self.extra, "浏览器")
        choice = ttk.Combobox(
            browser,
            textvariable=self.browser,
            state="readonly",
            values=["自动", "Chrome", "Edge"],
            width=8,
            font=u.font(),
        )
        choice.pack(side="left")
        choice.bind("<MouseWheel>", lambda _: "break")
        ttk.Checkbutton(browser, text="显示浏览器", variable=self.headed).pack(
            side="left", padx=8
        )
        ttk.Checkbutton(
            self.extra, text="限制网页联网（推荐）", variable=self.offline
        ).pack(anchor="w")
        ff = row(self.extra, "FFmpeg")
        u.button(ff, "浏览", self.chooseff, 62).pack(side="right")
        ttk.Entry(ff, textvariable=self.encoder, font=u.font(14), width=8).pack(
            side="left", fill="x", expand=True, padx=(0, 6)
        )
        self.encoder_status = u.label(self.extra, "", 13, MUTED)
        self.encoder_status.pack(anchor="w", pady=(0, 14))
        self.encoder.trace_add("write", self.detect)

    def lock_settings(self, busy):
        def lock(parent):
            for widget in parent.winfo_children():
                if isinstance(widget, ttk.Widget):
                    if not isinstance(widget, ttk.Scrollbar):
                        widget.state(["disabled" if busy else "!disabled"])
                elif hasattr(widget, "enable"):
                    widget.enable(not busy)
                else:
                    lock(widget)

        lock(self.settings)
        self.browse.text = "打开目录" if busy else "浏览"
        self.browse.command = self.openout if busy else self.chooseout
        self.browse.enable(True)
        self.export.command = self.cancel if busy else self.start
        self.export.kind = "neutral" if busy else "primary"
        self.export.text = "取消任务" if busy else self.export_title()
        self.export.enable(True)

    def toggle(self):
        opened = bool(self.extra.winfo_manager())
        if opened:
            self.extra.pack_forget()
        else:
            self.detect()
            self.extra.pack(fill="x")
        self.more.text = "﹀  高级设置" if opened else "︿  高级设置"
        self.more.draw()
        self.form.update_idletasks()
        self.form.canvas.yview_moveto(0 if opened else 1)

    def select_ratio(self, value):
        self.ratio.set(value)
        self.preset()

    def highlight(self, *_):
        for value, item in self.options.items():
            item.kind = "selected" if self.ratio.get() == value else "choice"
            item.draw()

    def export_title(self):
        return "⇧   批量导出 MP4" if len(self.files) > 1 else "⇧   导出 MP4"

    def hide_tip(self, *_):
        if self.tip_timer:
            self.root.after_cancel(self.tip_timer)
            self.tip_timer = None
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None

    def tip(self, event, path):
        self.hide_tip()

        def show():
            self.tip_timer = None
            win = self.tooltip = tk.Toplevel(self.root)
            win.overrideredirect(True)
            label = self.ui.label(win, path, 13, WHITE, wraplength=self.ui.px(470))
            label.configure(bg=DARK, padx=9, pady=5)
            label.pack()
            win.update_idletasks()
            x = min(event.x_root, win.winfo_screenwidth() - win.winfo_reqwidth() - 10)
            y = min(
                event.y_root + 20, win.winfo_screenheight() - win.winfo_reqheight() - 10
            )
            win.geometry(f"+{max(x, 0)}+{max(y, 0)}")

        self.tip_timer = self.root.after(550, show)

    def update_files(self):
        self.hide_tip()
        self.tasks = False
        self.totals.pack_forget()
        self.tools.pack(
            side="bottom", before=self.queue_area, fill="x", pady=(self.ui.px(15), 0)
        )
        self.add_btn.enable(True)
        self.clear_btn.enable(bool(self.files))
        self.lock_settings(False)
        self.count.configure(text=f"{len(self.files)} 个文件")
        self.dot.configure(fg=GREEN)
        self.status.configure(text="就绪")
        self.rows.clear()
        parent = self.queue_area.content
        for child in parent.winfo_children():
            child.destroy()
        u = self.ui
        if not self.files:
            empty = tk.Frame(parent, bg=WHITE, pady=u.px(40))
            empty.pack(fill="x")
            u.label(empty, "</>", 26, GREEN, True).pack()
            u.label(empty, "添加本地网页", 18, DARK, True).pack(pady=u.px(10))
            u.label(empty, "可多选 HTML 或 HTM 文件", 14, MUTED).pack()
            for widget in [empty, *empty.winfo_children()]:
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", lambda _: self.add())
        for index, path in enumerate(self.files):
            self.rows.append(FileRow(self, parent, index, path))
        self.hint = u.label(
            parent,
            "↗  在独立浏览器窗口中查看网页"
            if self.files
            else "仅查看或导出可信来源的网页",
            14,
            MUTED,
        )
        self.hint.pack(anchor="w", pady=u.px(15))
        self.queue_area.canvas.yview_moveto(0)
        self.view_buttons()

    def queue_view(self):
        self.hide_tip()
        self.tasks = True
        self.tools.pack_forget()
        self.hint.pack_forget()
        self.totals.pack(
            side="bottom", before=self.queue_area, fill="x", pady=(self.ui.px(6), 0)
        )
        self.add_btn.enable(False)
        self.lock_settings(True)
        self.total_label.configure(text="总进度")
        self.position.configure(text=f"共 {len(self.jobs)} 个文件")
        self.update_total(0)
        for row in self.rows:
            row.state("◷  等待中")
        self.queue_area.canvas.yview_moveto(0)

    def row_state(self, i, text, active=False, error=False):
        row = self.rows[i]
        row.state(text, active, error)
        if active:
            self.queue_area.reveal(row.frame)


class FileRow:
    def __init__(self, app, parent, index, path):
        self.app = app
        self.index = index
        self.path = Path(path)
        self.measurer = tkfont.Font(font=app.ui.font(16, True))
        u = app.ui
        px = u.px
        self.frame = f = tk.Frame(
            parent,
            bg=WHITE,
            height=px(74),
            highlightthickness=1,
            highlightbackground=LINE,
        )
        f.pack(fill="x", pady=(0, px(8)))
        f.pack_propagate(False)
        self.actions = tk.Frame(f, bg=WHITE)
        self.actions.pack(side="right", padx=(0, px(6)))
        self.view = u.button(
            self.actions, "查看网页 ↗", lambda: app.view(path), 96, "plain", 36, 14
        )
        self.view.pack(side="left")
        u.button(
            self.actions, "×", lambda: app.remove(index), 28, "plain", 36, 20
        ).pack(side="left")
        self.result = tk.Frame(f, bg=WHITE)
        self.label = u.label(self.result, "", 15, MUTED, True)
        self.label.pack(anchor="e")
        self.bar = ttk.Progressbar(self.result, maximum=100, length=px(104))
        self.icon = icon = tk.Canvas(
            f, bg=WHITE, highlightthickness=0, width=px(32), height=px(42)
        )
        icon.pack(side="left", padx=px(10))
        icon.create_line(
            *[px(x) for x in (3, 3, 20, 3, 29, 12, 29, 39, 3, 39, 3, 3)],
            fill=GREEN,
            width=px(2),
            joinstyle="round",
        )
        icon.create_line(
            *[px(x) for x in (20, 3, 20, 12, 29, 12)], fill=GREEN, width=px(1)
        )
        icon.create_text(px(16), px(24), text="</>", font=u.font(12, True), fill=GREEN)
        body = tk.Frame(f, bg=WHITE)
        body.pack(side="left", fill="x", expand=True)
        name = u.label(body, self.path.name, 16, INK, True, anchor="w", width=1)
        name.pack(fill="x")

        def fit(event):
            text = self.path.name
            if self.measurer.measure(text) > event.width - 2:
                lo, hi = 0, len(text)
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if self.measurer.measure(text[:mid] + "…") <= event.width - 2:
                        lo = mid
                    else:
                        hi = mid - 1
                text = text[:lo] + "…"
            name.configure(text=text)

        name.bind("<Configure>", fit)
        try:
            n = self.path.stat().st_size
            size = (
                f"{n / 1048576:.1f} MB"
                if n >= 1048576
                else f"{n / 1024:.0f} KB"
                if n >= 1024
                else f"{n} B"
            )
        except OSError:
            size = "文件不可用"
        detail = u.label(body, size, 13, MUTED, anchor="w", width=1)
        detail.pack(fill="x", pady=(px(2), 0))
        self.widgets = (f, icon, body, name, detail, self.result, self.label)
        for w in self.widgets:
            w.bind("<Double-Button-1>", lambda _: app.view(path))
            w.bind("<Enter>", lambda e: app.tip(e, path))
            w.bind("<Leave>", app.hide_tip)

    def state(self, text, active=False, error=False):
        self.actions.pack_forget()
        self.result.pack(side="right", before=self.icon, padx=self.app.ui.px(12))
        bg = "#f4fcf6" if active else WHITE
        self.frame.configure(highlightbackground=GREEN if active else LINE)
        for w in self.widgets:
            w.configure(bg=bg, cursor="hand2" if error else "arrow")
            w.unbind("<Double-Button-1>")
            if error:
                w.bind("<Button-1>", lambda _: self.app.inspect_row(self.index))
        self.label.configure(
            text=text,
            fg=RED if error else GREEN if active or text == "✓ 已完成" else MUTED,
        )
        if active:
            self.bar.pack(pady=(4, 0))
        else:
            self.bar.pack_forget()
