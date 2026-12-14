"""Tk widgets shared by the settings and export views."""

import struct
import tkinter as tk
import zlib
from tkinter import ttk

WHITE = "#ffffff"
MINT = "#e5f3e9"
GREEN = "#096334"
DARK = "#104529"
INK = "#19231e"
MUTED = "#5a6961"
LINE = "#d9e2db"
PALE = "#f2f7f4"
RED = "#b52c36"


def logo(size=64):
    """Small transparent PNG for both the Tk window and the Windows icon."""

    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    pixels = bytearray()
    for row in range(size):
        pixels.append(0)
        for col in range(size):
            x, y = (col + 0.5) / size, (row + 0.5) / size
            dx = max(0, abs(x - 0.5) - 0.3)
            dy = max(0, abs(y - 0.5) - 0.3)
            if dx * dx + dy * dy > 0.19**2:
                pixels.extend((0, 0, 0, 0))
            elif x >= 0.36 and abs(y - 0.5) < (0.77 - x) * 0.66:
                pixels.extend((255, 255, 255, 255))
            else:
                pixels.extend((9, 99, 52, 255))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(pixels))
        + chunk(b"IEND", b"")
    )


class Action(tk.Canvas):
    """Rounded Tk action with focus, keyboard activation and a disabled state."""

    def __init__(self, parent, text, command, font, width, height, kind="outline"):
        super().__init__(
            parent,
            width=width,
            height=height,
            highlightthickness=0,
            bg=parent["bg"],
            bd=0,
            takefocus=1,
            cursor="hand2",
        )
        self.kind = kind
        self.command = command
        self.text = text
        self.font = font
        self.enabled = True
        self.hover = False
        self.bind("<Configure>", self.draw)
        self.bind("<FocusIn>", self.draw)
        self.bind("<FocusOut>", self.draw)
        self.bind("<Enter>", lambda _: self.over(True))
        self.bind("<Leave>", lambda _: self.over(False))
        self.bind("<ButtonRelease-1>", lambda e: self.invoke() if self.hover else None)
        for key in ("<space>", "<Return>"):
            self.bind(key, lambda _: self.invoke())

    def over(self, value):
        self.hover = value
        self.draw()

    def invoke(self):
        if self.enabled:
            self.command()

    def enable(self, enabled):
        self.enabled = enabled
        self.configure(takefocus=enabled, cursor="hand2" if enabled else "arrow")
        self.draw()

    def draw(self, *_):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4 or h < 4:
            return
        self.delete("all")
        fill, stroke, fg = {
            "primary": (GREEN, GREEN, WHITE),
            "outline": (WHITE, "#579171", GREEN),
            "plain": (self["bg"], self["bg"], GREEN),
            "neutral": (WHITE, "#a4b5ab", INK),
            "choice": (WHITE, LINE, INK),
            "selected": ("#cef0db", "#74ac87", DARK),
        }[self.kind]
        if not self.enabled:
            fill, stroke, fg = (
                ("#dceee0" if self.kind == "selected" else "#f3f5f4"),
                LINE,
                "#838b86",
            )
        elif self.hover:
            fill = "#07502a" if self.kind == "primary" else "#d8efdf"
        focus = self.focus_get() == self
        r = min(9, h // 5)
        self.create_polygon(
            1,
            1,
            r,
            1,
            w - r,
            1,
            w - 1,
            1,
            w - 1,
            r,
            w - 1,
            h - r,
            w - 1,
            h - 1,
            w - r,
            h - 1,
            r,
            h - 1,
            1,
            h - 1,
            1,
            h - r,
            1,
            r,
            smooth=True,
            fill=fill,
            outline="#30a26b" if focus else stroke,
            width=2 if focus else 1,
        )
        self.create_text(w / 2, h / 2, text=self.text, font=self.font, fill=fg)


class ScrollArea(tk.Frame):
    def __init__(self, parent, bg=WHITE):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, width=1, height=1)
        self.bar = ttk.Scrollbar(self, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=bg)
        self.slot = self.canvas.create_window(0, 0, anchor="nw", window=self.content)
        self.content.bind("<Configure>", self.fit)
        self.canvas.bind("<Configure>", self.fit)

    def fit(self, *_):
        self.canvas.itemconfigure(self.slot, width=max(1, self.canvas.winfo_width()))
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        if self.content.winfo_reqheight() > self.canvas.winfo_height():
            if not self.bar.winfo_manager():
                self.bar.pack(side="right", fill="y")
        else:
            self.bar.pack_forget()
            self.canvas.yview_moveto(0)

    def reveal(self, row):
        self.update_idletasks()
        top = self.canvas.canvasy(0)
        bottom = row.winfo_y() + row.winfo_height()
        if bottom > top + self.canvas.winfo_height() or row.winfo_y() < top:
            self.canvas.yview_moveto(
                row.winfo_y() / max(1, self.content.winfo_height())
            )


class Theme:
    def __init__(self, root):
        self.scale = max(
            0.83,
            min(
                root.winfo_fpixels("1i") / 96,
                root.winfo_screenwidth() / 810,
                (root.winfo_screenheight() - 78) / 560,
            ),
        )
        st = ttk.Style(root)
        st.theme_use("clam")
        st.configure(
            ".",
            background=WHITE,
            foreground=INK,
            font=self.font(),
            bordercolor=LINE,
            lightcolor=WHITE,
            darkcolor=WHITE,
        )
        for name in ("TEntry", "TCombobox", "TSpinbox"):
            st.configure(
                name,
                padding=self.px(7),
                fieldbackground=WHITE,
                arrowsize=self.px(14),
                arrowcolor=MUTED,
            )
            st.map(
                name,
                bordercolor=[("focus", GREEN)],
                fieldbackground=[("disabled", "#f2f3f3"), ("readonly", WHITE)],
                selectbackground=[("!focus", WHITE)],
                selectforeground=[("!focus", INK)],
            )
        st.configure(
            "Horizontal.TProgressbar",
            background=GREEN,
            troughcolor="#d7e6dd",
            borderwidth=0,
            lightcolor=GREEN,
            darkcolor=GREEN,
            thickness=self.px(9),
        )
        st.configure("TCheckbutton", background=WHITE)
        st.map("TCheckbutton", background=[("active", PALE)])
        root.icon = tk.PhotoImage(data=logo())
        root.iconphoto(True, root.icon)
        root.option_add("*TCombobox*Listbox.font", self.font())

    def px(self, x):
        return round(x * self.scale)

    def font(self, size=15, bold=False):
        return ("Microsoft YaHei UI", -self.px(size), "bold" if bold else "normal")

    def label(self, parent, text="", size=15, color=INK, bold=False, **kw):
        return tk.Label(
            parent,
            text=text,
            bg=parent["bg"],
            fg=color,
            font=self.font(size, bold),
            bd=0,
            padx=0,
            pady=0,
            **kw,
        )

    def button(self, parent, text, cmd, width=90, kind="outline", height=38, size=15):
        return Action(
            parent,
            text,
            cmd,
            self.font(size, kind == "primary"),
            self.px(width),
            self.px(height),
            kind,
        )
