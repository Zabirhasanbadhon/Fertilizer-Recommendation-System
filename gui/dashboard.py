import tkinter as tk

from src import analytics
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, StatCard, embed_figure, fill_table, heading, make_table


class DashboardPage(BasePage):
    title = "Dashboard"
    subtitle = "Overview of the model, dataset and your recent recommendations"
    needs_model = True

    def build(self):
        row = tk.Frame(self.body, bg=COLORS["bg"])
        row.grid(row=0, column=0, sticky="ew", pady=(4, 12))
        self.stats = {}
        for i, key in enumerate(["Total predictions", "Supported crop types",
                                 "Fertilizer categories", "Best model", "Model accuracy"]):
            row.columnconfigure(i, weight=1, uniform="stat")
            card = StatCard(row, key)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            self.stats[key] = card

        lower = tk.Frame(self.body, bg=COLORS["bg"])
        lower.grid(row=1, column=0, sticky="nsew")
        lower.columnconfigure(0, weight=3, uniform="low")
        lower.columnconfigure(1, weight=2, uniform="low")

        left = Card(lower)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        heading(left, "Recent recommendations", COLORS["card"]).pack(anchor="w", pady=(0, 8))
        frame, self.table = make_table(
            left, ("Time", "Crop", "Soil", "Fertilizer", "Confidence"),
            widths={"Time": 130, "Crop": 90, "Soil": 70, "Fertilizer": 90, "Confidence": 80}, height=9)
        frame.pack(fill="both", expand=True)

        right = Card(lower)
        right.grid(row=0, column=1, sticky="nsew")
        heading(right, "Fertilizer recommendation overview", COLORS["card"]).pack(anchor="w")
        self.chart_host = tk.Frame(right, bg=COLORS["card"], height=300)
        self.chart_host.pack(fill="both", expand=True)

    def refresh(self):
        ctx = self.ctx
        count = "-"
        rows = []
        if ctx.db is not None:
            try:
                count = ctx.db.count()
                for r in ctx.db.list(limit=8):
                    conf = f"{r['confidence']:.0%}" if r["confidence"] is not None else "n/a"
                    rows.append((r["timestamp"].replace("T", " "), r["crop_type"], r["soil_type"],
                                 r["fertilizer"], conf))
            except Exception as exc:  # DB errors must not break the dashboard
                self.notice.configure(text=str(exc))
        fill_table(self.table, rows)
        self.stats["Total predictions"].set(count)
        if ctx.model_ready:
            m = ctx.metrics
            best = m["best_model"]
            self.stats["Supported crop types"].set(len(m["categories"]["Crop Type"]))
            self.stats["Fertilizer categories"].set(len(m["classes"]))
            self.stats["Best model"].set(best)
            self.stats["Model accuracy"].set(f"{m['models'][best]['accuracy']:.1%}")
        else:
            for k in list(self.stats)[1:]:
                self.stats[k].set("-")
        if ctx.df is not None:
            embed_figure(self.chart_host, analytics.fig_fertilizer_distribution(ctx.df))
