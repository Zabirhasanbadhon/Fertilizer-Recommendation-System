"""Reusable Tkinter widgets and the base class for pages."""
import tkinter as tk
from tkinter import ttk

from .styles import COLORS, FONTS


class Card(tk.Frame):
    """White 'card' with a thin border."""

    def __init__(self, parent, **kw):
        kw.setdefault("padx", 16)
        kw.setdefault("pady", 14)
        super().__init__(parent, bg=COLORS["card"], highlightbackground=COLORS["border"],
                         highlightthickness=1, bd=0, **kw)


class WrapLabel(tk.Label):
    """Label whose text re-wraps when the widget is resized."""

    def __init__(self, parent, text="", font=None, fg=None, bg=None, **kw):
        bg = bg or parent.cget("bg")
        super().__init__(parent, text=text, font=font or FONTS["body"], fg=fg or COLORS["text"],
                         bg=bg, justify="left", anchor="w", **kw)
        self.bind("<Configure>", lambda e: self.configure(wraplength=max(e.width - 4, 100)))


def heading(parent, text, bg=None):
    return tk.Label(parent, text=text, font=FONTS["heading"], fg=COLORS["primary"],
                    bg=bg or parent.cget("bg"), anchor="w")


class StatCard(Card):
    def __init__(self, parent, title, value="-"):
        super().__init__(parent)
        tk.Label(self, text=title, font=FONTS["muted"], fg=COLORS["muted"], bg=COLORS["card"],
                 anchor="w").pack(fill="x")
        self.value = tk.Label(self, text=value, font=FONTS["stat"], fg=COLORS["primary"],
                              bg=COLORS["card"], anchor="w")
        self.value.pack(fill="x")

    def set(self, value):
        self.value.configure(text=str(value))


def scrollable(parent):
    """Vertically scrollable area. Returns (outer_frame, inner_frame, canvas)."""
    outer = tk.Frame(parent, bg=COLORS["bg"])
    canvas = tk.Canvas(outer, bg=COLORS["bg"], highlightthickness=0)
    vsb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=COLORS["bg"])
    window = canvas.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
    canvas.configure(yscrollcommand=vsb.set)
    canvas.pack(side="left", fill="both", expand=True)
    vsb.pack(side="right", fill="y")
    return outer, inner, canvas


def make_table(parent, columns, widths=None, height=8, anchors=None):
    """Treeview with a vertical scrollbar. Returns (frame, tree)."""
    frame = tk.Frame(parent, bg=COLORS["card"])
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height, selectmode="browse")
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    for i, col in enumerate(columns):
        tree.heading(col, text=col)
        tree.column(col, width=(widths or {}).get(col, 100),
                    anchor=(anchors or {}).get(col, "w"), stretch=True)
    tree.pack(side="left", fill="both", expand=True)
    vsb.pack(side="right", fill="y")
    return frame, tree


def fill_table(tree, rows, iids=None):
    tree.delete(*tree.get_children())
    for i, row in enumerate(rows):
        tree.insert("", "end", iid=str(iids[i]) if iids else None, values=row)


def clear_children(frame):
    for child in frame.winfo_children():
        child.destroy()


def embed_figure(parent, fig, height=None):
    """Embed a Matplotlib Figure in ``parent`` (any previous content is removed)."""
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # lazy: needs Tk
    clear_children(parent)
    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.draw()
    widget = canvas.get_tk_widget()
    if height:
        widget.configure(height=height)
    widget.pack(fill="both", expand=True)
    return canvas


class BasePage(tk.Frame):
    """Page with title, optional warning banner and scrollable body."""

    title = ""
    subtitle = ""
    needs_model = True      # show a banner when the model is unavailable

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.ctx = app.ctx
        head = tk.Frame(self, bg=COLORS["bg"])
        head.pack(fill="x", padx=24, pady=(18, 6))
        tk.Label(head, text=self.title, font=FONTS["title"], fg=COLORS["primary"],
                 bg=COLORS["bg"]).pack(anchor="w")
        if self.subtitle:
            tk.Label(head, text=self.subtitle, font=FONTS["subtitle"], fg=COLORS["muted"],
                     bg=COLORS["bg"]).pack(anchor="w")
        self.notice = WrapLabel(self, fg=COLORS["warn_text"], bg=COLORS["warn_bg"],
                                padx=12, pady=10)
        outer, self.body, self.canvas = scrollable(self)
        self._outer = outer
        outer.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        self.body.columnconfigure(0, weight=1)
        self.build()

    # subclasses override
    def build(self):
        pass

    def refresh(self):
        pass

    def on_show(self):
        message = self.ctx.status_message if self.needs_model else ""
        if message:
            self.notice.configure(text=message)
            self.notice.pack(fill="x", padx=24, pady=(0, 8), before=self._outer)
        else:
            self.notice.pack_forget()
        self.refresh()
