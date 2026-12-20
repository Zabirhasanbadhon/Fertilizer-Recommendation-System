import tkinter as tk
from tkinter import ttk

from src.config import CATEGORICAL_FEATURES, FIELD_LABELS, FIELD_UNITS, NUMERIC_FEATURES
from .reports_page import export_pdf_dialog
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, WrapLabel, fill_table, heading, make_table


class RecommendationPage(BasePage):
    title = "Fertilizer Recommendation"
    subtitle = "Enter soil and crop information to get a model-based fertilizer suggestion"

    def build(self):
        self.vars = {f: tk.StringVar() for f in NUMERIC_FEATURES + CATEGORICAL_FEATURES}
        self.hints, self.err_labels, self.combos = {}, {}, {}

        form = Card(self.body)
        form.grid(row=0, column=0, sticky="ew", pady=(4, 12))
        heading(form, "Input parameters", COLORS["card"]).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))
        for c in (1, 3):
            form.columnconfigure(c, weight=1)

        groups = [
            ("Environment", ["Temperature", "Humidity"]),
            ("Soil", ["Moisture", "Soil Type", "Nitrogen", "Phosphorus", "Potassium"]),
            ("Crop", ["Crop Type"]),
        ]
        fields = [f for _, fs in groups for f in fs]
        for i, field in enumerate(fields):
            r, col = 1 + (i // 2) * 3, (i % 2) * 2
            unit = FIELD_UNITS.get(field)
            label = FIELD_LABELS[field] + (f" ({unit})" if unit else "")
            tk.Label(form, text=label, font=FONTS["bold"], bg=COLORS["card"], fg=COLORS["text"],
                     anchor="w").grid(row=r, column=col, columnspan=2, sticky="w", pady=(6, 0), padx=(0 if col == 0 else 16, 0))
            if field in CATEGORICAL_FEATURES:
                w = ttk.Combobox(form, textvariable=self.vars[field], state="readonly", values=[])
                self.combos[field] = w
            else:
                w = ttk.Entry(form, textvariable=self.vars[field])
            w.grid(row=r + 1, column=col, columnspan=2, sticky="ew", padx=(0 if col == 0 else 16, 0))
            hint = tk.Label(form, text="", font=FONTS["muted"], bg=COLORS["card"], fg=COLORS["muted"], anchor="w")
            hint.grid(row=r + 2, column=col, columnspan=2, sticky="w", padx=(0 if col == 0 else 16, 0))
            self.hints[field] = hint

        self.error_label = WrapLabel(form, fg=COLORS["danger"], bg=COLORS["card"])
        n_rows = 1 + ((len(fields) + 1) // 2) * 3
        self.error_label.grid(row=n_rows, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        btns = tk.Frame(form, bg=COLORS["card"])
        btns.grid(row=n_rows + 1, column=0, columnspan=4, sticky="w", pady=(10, 0))
        ttk.Button(btns, text="Recommend Fertilizer", style="Accent.TButton",
                   command=self.on_recommend).pack(side="left")
        ttk.Button(btns, text="Clear Form", style="Secondary.TButton",
                   command=self.on_clear).pack(side="left", padx=8)

        self.result_card = Card(self.body)
        self.result_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        self.result_card.grid_remove()
        self._build_result()

    def _build_result(self):
        c = self.result_card
        heading(c, "Recommendation result", COLORS["card"]).pack(anchor="w")
        self.lbl_fert = tk.Label(c, font=FONTS["big"], fg=COLORS["primary"], bg=COLORS["card"], anchor="w")
        self.lbl_fert.pack(fill="x", pady=(4, 0))
        self.lbl_conf = tk.Label(c, font=FONTS["bold"], fg=COLORS["muted"], bg=COLORS["card"], anchor="w")
        self.lbl_conf.pack(fill="x")
        self.lbl_model = tk.Label(c, font=FONTS["body"], fg=COLORS["muted"], bg=COLORS["card"], anchor="w")
        self.lbl_model.pack(fill="x", pady=(0, 8))
        self.lbl_explain = WrapLabel(c, bg=COLORS["card"])
        self.lbl_explain.pack(fill="x", pady=(0, 8))

        tk.Label(c, text="Top predicted classes", font=FONTS["bold"], bg=COLORS["card"], anchor="w").pack(fill="x")
        frame, self.top_table = make_table(c, ("Rank", "Fertilizer", "Estimated probability"),
                                           widths={"Rank": 60, "Fertilizer": 160, "Estimated probability": 160}, height=3)
        frame.pack(fill="x", pady=(2, 8))

        tk.Label(c, text="Input summary", font=FONTS["bold"], bg=COLORS["card"], anchor="w").pack(fill="x")
        self.lbl_inputs = WrapLabel(c, bg=COLORS["card"])
        self.lbl_inputs.pack(fill="x", pady=(2, 8))

        tk.Label(c, text="NPK values of matching dataset records (context only - not a requirement)",
                 font=FONTS["bold"], bg=COLORS["card"], anchor="w").pack(fill="x")
        frame, self.ref_table = make_table(c, ("Nutrient", "Your value", "Dataset min", "Dataset median", "Dataset max"),
                                           widths={k: 110 for k in ("Nutrient", "Your value", "Dataset min", "Dataset median", "Dataset max")},
                                           height=3)
        frame.pack(fill="x", pady=(2, 8))
        self.lbl_ref_note = WrapLabel(c, fg=COLORS["muted"], bg=COLORS["card"], font=FONTS["muted"])
        self.lbl_ref_note.pack(fill="x", pady=(0, 8))

        tk.Label(c, text="General fertilizer information (reference - separate from the prediction)",
                 font=FONTS["bold"], bg=COLORS["card"], anchor="w").pack(fill="x")
        self.lbl_info = WrapLabel(c, bg=COLORS["card"])
        self.lbl_info.pack(fill="x", pady=(2, 8))
        self.lbl_saved = WrapLabel(c, fg=COLORS["muted"], bg=COLORS["card"], font=FONTS["muted"])
        self.lbl_saved.pack(fill="x")
        ttk.Button(c, text="Generate PDF report", style="Secondary.TButton",
                   command=self.on_pdf).pack(anchor="w", pady=(8, 0))

    def refresh(self):
        ranges, cats = self.ctx.ranges, self.ctx.categories
        for field, combo in self.combos.items():
            combo.configure(values=cats.get(field, []))
        for field, hint in self.hints.items():
            if field in ranges:
                lo, hi = ranges[field]
                unit = FIELD_UNITS.get(field, "")
                hint.configure(text=f"Supported range: {lo:g} to {hi:g} {unit}".strip())
            elif field in CATEGORICAL_FEATURES:
                hint.configure(text="Choose from the list")
            else:
                hint.configure(text="")

    def on_clear(self):
        for v in self.vars.values():
            v.set("")
        self.error_label.configure(text="")
        self.result_card.grid_remove()

    def on_recommend(self):
        raw = {k: v.get() for k, v in self.vars.items()}
        result, errors = self.ctx.recommend(raw)
        if errors:
            self.error_label.configure(text="\n".join(f"• {m}" for m in errors.values()))
            self.result_card.grid_remove()
            return
        self.error_label.configure(text="")
        self.show_result(result)
        self.app.notify_data_changed()

    def show_result(self, r):
        self.result_card.grid()
        self.lbl_fert.configure(text=r["fertilizer"])
        conf = r["confidence"]
        self.lbl_conf.configure(
            text=(f"Model confidence: {conf:.1%} (estimated class probability, not a guarantee of effectiveness)"
                  if conf is not None else "Confidence: not available for this model"))
        self.lbl_model.configure(text=f"Model: {r['model_name']}   |   {r['timestamp'].replace('T', ' ')}")
        self.lbl_explain.configure(text=r["explanation"])
        fill_table(self.top_table, [(i + 1, n, f"{p:.1%}") for i, (n, p) in enumerate(r["top3"])])
        i = r["inputs"]
        self.lbl_inputs.configure(text=(
            f"Crop: {i['Crop Type']}   |   Soil: {i['Soil Type']}   |   Temperature: {i['Temperature']:g} °C   |   "
            f"Humidity: {i['Humidity']:g} %   |   Moisture: {i['Moisture']:g} %   |   "
            f"N: {i['Nitrogen']:g}   P: {i['Phosphorus']:g}   K: {i['Potassium']:g}"))
        ref = r["dataset_reference"]
        rows = [(n, f"{i[n]:g}", f"{ref['stats'][n]['min']:g}", f"{ref['stats'][n]['median']:g}",
                 f"{ref['stats'][n]['max']:g}") for n in ("Nitrogen", "Phosphorus", "Potassium") if n in ref["stats"]]
        fill_table(self.ref_table, rows)
        self.lbl_ref_note.configure(text=f"Based on {ref['n_records']} dataset record(s) ({ref['scope']} subset).")
        info = r["fertilizer_info"]
        self.lbl_info.configure(text=(
            f"{info['name']}\nComposition: {info['composition']}\nCommon use: {info['use']}\n"
            f"Crop information: {info['crop_info']}\nApplication: {info['considerations']}\n"
            f"Safety: {info['safety']}\nReferences: " + "; ".join(info["references"])))
        self.lbl_saved.configure(
            text="Saved to prediction history." if r["history_saved"]
            else f"Not saved to history: {r['history_error']}")

    def on_pdf(self):
        if self.ctx.last_result:
            export_pdf_dialog(self.app, self.ctx.last_result["record"])
