import tkinter as tk

from src import analytics
from src.config import FIELD_LABELS, FIELD_UNITS, NUMERIC_FEATURES
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, WrapLabel, embed_figure, fill_table, heading, make_table


class SoilAnalysisPage(BasePage):
    title = "Soil Analysis"
    subtitle = "Your latest entered values shown against the dataset (no deficiency classification)"

    def build(self):
        self.msg = WrapLabel(self.body, fg=COLORS["muted"])
        self.msg.grid(row=0, column=0, sticky="ew", pady=4)
        self.content = tk.Frame(self.body, bg=COLORS["bg"])
        self.content.grid(row=1, column=0, sticky="nsew")
        self.content.columnconfigure(0, weight=1, uniform="a")
        self.content.columnconfigure(1, weight=1, uniform="a")

        left = Card(self.content)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        heading(left, "Measured values", COLORS["card"]).pack(anchor="w", pady=(0, 6))
        self.crop_lbl = tk.Label(left, font=FONTS["bold"], bg=COLORS["card"], fg=COLORS["text"], anchor="w")
        self.crop_lbl.pack(fill="x")
        self.soil_lbl = tk.Label(left, font=FONTS["body"], bg=COLORS["card"], fg=COLORS["text"], anchor="w")
        self.soil_lbl.pack(fill="x", pady=(0, 6))
        cols = ("Parameter", "Your value", "Unit", "Dataset range", "Position in dataset")
        frame, self.table = make_table(left, cols, widths={"Parameter": 110, "Your value": 80, "Unit": 90,
                                                           "Dataset range": 100, "Position in dataset": 120}, height=7)
        frame.pack(fill="both", expand=True)
        WrapLabel(left, fg=COLORS["muted"], bg=COLORS["card"], font=FONTS["muted"], text=(
            "'Position in dataset' is the percentage of dataset records at or below your value. "
            "It is context only. No universal NPK thresholds are used, and no verified crop-specific "
            "reference ranges are bundled, so values are not labelled deficient, optimal or excessive. "
            "For agronomic interpretation consult BARC / BARI / DAE guidance and a local soil test.")
        ).pack(fill="x", pady=(8, 0))

        right = Card(self.content)
        right.grid(row=0, column=1, sticky="nsew")
        heading(right, "NPK chart", COLORS["card"]).pack(anchor="w")
        self.chart_host = tk.Frame(right, bg=COLORS["card"], height=320)
        self.chart_host.pack(fill="both", expand=True)

    def refresh(self):
        result = self.ctx.last_result
        if not result or self.ctx.df is None:
            self.msg.configure(text="No soil data yet. Run a recommendation first and your values will appear here.")
            self.content.grid_remove()
            return
        self.msg.configure(text="")
        self.content.grid()
        i, df = result["inputs"], self.ctx.df
        self.crop_lbl.configure(text=f"Crop type: {i['Crop Type']}")
        self.soil_lbl.configure(text=f"Soil type: {i['Soil Type']}")
        rows = []
        for f in NUMERIC_FEATURES:
            pct = (df[f] <= i[f]).mean() * 100
            rows.append((FIELD_LABELS[f], f"{i[f]:g}", FIELD_UNITS.get(f, ""),
                         f"{df[f].min():g} - {df[f].max():g}", f"{pct:.0f}th percentile"))
        fill_table(self.table, rows)
        embed_figure(self.chart_host, analytics.fig_npk_measured(i, df))
