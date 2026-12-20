"""Main window: sidebar navigation + page container."""
import logging
import queue
import threading
import tkinter as tk
from tkinter import ttk

from src.config import APP_NAME, APP_VERSION, ICON_PATH
from .about_page import AboutPage
from .analytics_page import AnalyticsPage
from .dashboard import DashboardPage
from .history_page import HistoryPage
from .model_performance_page import ModelPerformancePage
from .recommendation_page import RecommendationPage
from .reports_page import ReportsPage
from .settings_page import SettingsPage
from .soil_analysis_page import SoilAnalysisPage
from .styles import COLORS, FONTS, apply_styles
from .widgets import BasePage

logger = logging.getLogger(__name__)

NAV = [
    ("dashboard", "Dashboard", "⌂", DashboardPage),
    ("recommendation", "Fertilizer Recommendation", "✿", RecommendationPage),
    ("soil", "Soil Analysis", "◍", SoilAnalysisPage),
    ("history", "Prediction History", "☰", HistoryPage),
    ("performance", "Model Performance", "◆", ModelPerformancePage),
    ("analytics", "Analytics", "▲", AnalyticsPage),
    ("reports", "Reports", "▤", ReportsPage),
    ("settings", "Settings", "⚙", SettingsPage),
    ("about", "About", "ℹ", AboutPage),
]


class ErrorPage(BasePage):
    needs_model = False

    def __init__(self, parent, app, title, error):
        self.title, self._error = title, error
        super().__init__(parent, app)

    def build(self):
        tk.Label(self.body, text=f"This page could not be loaded:\n{self._error}", fg=COLORS["danger"],
                 bg=COLORS["bg"], font=FONTS["body"], justify="left").grid(row=0, column=0, sticky="w")


class App(tk.Tk):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry("1240x780")
        self.minsize(1000, 650)
        apply_styles(self)
        self._set_icon()
        self.pages, self.nav_buttons, self.current = {}, {}, None
        self._queue = queue.Queue()

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self._build_sidebar()
        self.container = tk.Frame(self, bg=COLORS["bg"])
        self.container.grid(row=0, column=1, sticky="nsew")
        self.container.rowconfigure(0, weight=1)
        self.container.columnconfigure(0, weight=1)
        self.status = tk.Label(self, text="Loading dataset and model...", anchor="w", bg="#E3EEE1",
                               fg=COLORS["primary"], font=FONTS["muted"], padx=12, pady=4)
        self.status.grid(row=1, column=0, columnspan=2, sticky="ew")

        for key, label, _icon, cls in NAV:
            try:
                page = cls(self.container, self)
            except Exception as exc:  # one broken page must not stop the app
                logger.exception("Page %s failed to build", key)
                page = ErrorPage(self.container, self, label, exc)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page

        self.bind_all("<MouseWheel>", self._on_wheel)
        self.show_page("dashboard")
        threading.Thread(target=self._startup_worker, daemon=True).start()
        self.after(150, self._poll_startup)

    # ---- startup -------------------------------------------------------
    def _startup_worker(self):
        try:
            self.ctx.initialize(progress=lambda m: self._queue.put(("progress", m)))
        except Exception:
            logger.exception("Startup failed")
            self.ctx.loading = False
            self.ctx.errors.append("Unexpected error during start-up. See logs/app.log.")
        self._queue.put(("done", None))

    def _poll_startup(self):
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "progress":
                    self.status.configure(text=payload)
                else:
                    self.notify_data_changed()
                    return
        except queue.Empty:
            pass
        self.after(150, self._poll_startup)

    # ---- navigation ----------------------------------------------------
    def _build_sidebar(self):
        side = tk.Frame(self, bg=COLORS["sidebar"], width=240)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        head = tk.Frame(side, bg=COLORS["sidebar"])
        head.pack(fill="x", padx=16, pady=(20, 16))
        self._logo = None
        try:
            from PIL import Image, ImageTk
            if ICON_PATH.exists():
                self._logo = ImageTk.PhotoImage(Image.open(ICON_PATH).resize((38, 38)))
                tk.Label(head, image=self._logo, bg=COLORS["sidebar"]).pack(side="left")
        except Exception:
            logger.warning("Could not load logo image", exc_info=True)
        tk.Label(head, text="ZaBir\nHaSan", font=(FONTS["title"][0], 13, "bold"),
                 fg="white", bg=COLORS["sidebar"], justify="left").pack(side="left", padx=10)
        for key, label, icon, _cls in NAV:
            btn = tk.Label(side, text=f"  {icon}   {label}", anchor="w", font=FONTS["nav"],
                           fg=COLORS["sidebar_text"], bg=COLORS["sidebar"], padx=14, pady=10, cursor="hand2")
            btn.pack(fill="x")
            btn.bind("<Button-1>", lambda e, k=key: self.show_page(k))
            btn.bind("<Enter>", lambda e, b=btn, k=key: b.configure(
                bg=COLORS["sidebar_active"] if k == self.current else COLORS["sidebar_hover"]))
            btn.bind("<Leave>", lambda e, b=btn, k=key: b.configure(
                bg=COLORS["sidebar_active"] if k == self.current else COLORS["sidebar"]))
            self.nav_buttons[key] = btn
        tk.Label(side, text=f"v{APP_VERSION}", fg=COLORS["sidebar_muted"], bg=COLORS["sidebar"],
                 font=FONTS["muted"]).pack(side="bottom", pady=12)

    def show_page(self, key):
        self.current = key
        for k, b in self.nav_buttons.items():
            b.configure(bg=COLORS["sidebar_active"] if k == key else COLORS["sidebar"])
        page = self.pages[key]
        page.tkraise()
        try:
            page.on_show()
        except Exception:
            logger.exception("Error while showing page %s", key)

    def notify_data_changed(self):
        """Called after data/model/history changes so the visible page updates."""
        self.status.configure(text=self.ctx.status_message.split("\n")[0] if self.ctx.status_message
                              else f"Ready - best model: {self.ctx.metrics['best_model']}"
                              if self.ctx.metrics else "Ready")
        if self.current:
            self.show_page(self.current)

    def _on_wheel(self, event):
        if isinstance(event.widget, (ttk.Treeview, tk.Text, ttk.Combobox)):
            return
        page = self.pages.get(self.current)
        canvas = getattr(page, "canvas", None)
        if canvas is not None:
            canvas.yview_scroll(int(-event.delta / 120), "units")

    def _set_icon(self):
        try:
            from PIL import Image, ImageTk
            if ICON_PATH.exists():
                self._icon = ImageTk.PhotoImage(Image.open(ICON_PATH))
                self.iconphoto(True, self._icon)
        except Exception:
            logger.warning("Could not set window icon", exc_info=True)
