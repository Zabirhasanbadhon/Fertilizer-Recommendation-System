import tkinter as tk
from tkinter import ttk

from src import analytics
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, WrapLabel, embed_figure

CHARTS = [
    "Fertilizer recommendation distribution (dataset)",
    "Crop type distribution (dataset)",
    "Soil type distribution (dataset)",
    "N, P, K comparison by fertilizer (dataset)",
    "Prediction trends over time (history)",
    "Model accuracy comparison",
    "Confusion matrix of the selected model",
]


class AnalyticsPage(BasePage):
    title = "Analytics"
    subtitle = "Charts computed from the dataset, your prediction history and the model results"
    needs_model = False

    def build(self):
        bar = tk.Frame(self.body, bg=COLORS["bg"])
        bar.grid(row=0, column=0, sticky="ew", pady=(4, 8))
        tk.Label(bar, text="Chart:", font=FONTS["bold"], bg=COLORS["bg"]).pack(side="left")
        self.choice = tk.StringVar(value=CHARTS[0])
        cb = ttk.Combobox(bar, textvariable=self.choice, values=CHARTS, state="readonly", width=52)
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda e: self.draw())
        card = Card(self.body)
        card.grid(row=1, column=0, sticky="nsew")
        self.host = tk.Frame(card, bg=COLORS["card"], height=470)
        self.host.pack(fill="both", expand=True)
        self.note = WrapLabel(self.body, fg=COLORS["muted"], font=FONTS["muted"])
        self.note.grid(row=2, column=0, sticky="ew", pady=6)

    def refresh(self):
        self.draw()

    def draw(self):
        ctx, idx = self.ctx, CHARTS.index(self.choice.get())
        try:
            if idx == 4:
                rows = ctx.db.list() if ctx.db else []
                fig = analytics.fig_prediction_trend(rows)
            elif idx in (0, 1, 2, 3):
                if ctx.df is None:
                    return self._unavailable("The dataset is not loaded.")
                fig = [analytics.fig_fertilizer_distribution, analytics.fig_crop_distribution,
                       analytics.fig_soil_distribution, analytics.fig_npk_by_fertilizer][idx](ctx.df)
            else:
                if not ctx.metrics:
                    return self._unavailable("No trained model is available.")
                if idx == 5:
                    fig = analytics.fig_model_comparison(ctx.metrics)
                else:
                    best = ctx.metrics["best_model"]
                    fig = analytics.fig_confusion_matrix(
                        ctx.metrics["models"][best]["confusion_matrix"], ctx.metrics["classes"],
                        f"Confusion matrix - {best} (test set)")
            embed_figure(self.host, fig)
            self.note.configure(text="")
        except Exception as exc:
            self._unavailable(f"Could not draw this chart: {exc}")

    def _unavailable(self, msg):
        for child in self.host.winfo_children():
            child.destroy()
        self.note.configure(text=msg)
