import tkinter as tk
from tkinter import ttk

from src import analytics
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, WrapLabel, embed_figure, fill_table, heading, make_table

COLS = ("Model", "Accuracy", "Precision (macro)", "Recall (macro)", "F1 (macro)",
        "F1 (weighted)", "CV F1 (macro)")


class ModelPerformancePage(BasePage):
    title = "Model Performance"
    subtitle = "Held-out test-set results for every trained model"

    def build(self):
        self.best_lbl = tk.Label(self.body, font=FONTS["heading"], fg=COLORS["primary"],
                                 bg=COLORS["bg"], anchor="w")
        self.best_lbl.grid(row=0, column=0, sticky="ew", pady=(4, 0))
        self.method_lbl = WrapLabel(self.body, fg=COLORS["muted"], bg=COLORS["bg"])
        self.method_lbl.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        card = Card(self.body)
        card.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        frame, self.table = make_table(card, COLS, widths={c: 110 for c in COLS} | {"Model": 150}, height=7)
        frame.pack(fill="x")
        WrapLabel(card, fg=COLORS["muted"], bg=COLORS["card"], font=FONTS["muted"], text=(
            "Test-set performance does not guarantee the same performance on every farm or soil "
            "condition. The dataset is small and results can vary with a different train/test split.")
        ).pack(fill="x", pady=(8, 0))

        detail = Card(self.body)
        detail.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        detail.columnconfigure(0, weight=1, uniform="d")
        detail.columnconfigure(1, weight=1, uniform="d")
        top = tk.Frame(detail, bg=COLORS["card"])
        top.grid(row=0, column=0, columnspan=2, sticky="w")
        heading(top, "Details for model:", COLORS["card"]).pack(side="left")
        self.sel = tk.StringVar()
        self.combo = ttk.Combobox(top, textvariable=self.sel, state="readonly", width=24)
        self.combo.pack(side="left", padx=8)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.show_detail())
        self.report = tk.Text(detail, height=18, font=("Consolas", 9), bg="#FAFCF9", relief="flat",
                              highlightthickness=1, highlightbackground=COLORS["border"], wrap="none")
        self.report.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(8, 0))
        self.cm_host = tk.Frame(detail, bg=COLORS["card"], height=360)
        self.cm_host.grid(row=1, column=1, sticky="nsew", pady=(8, 0))

        cmp_card = Card(self.body)
        cmp_card.grid(row=4, column=0, sticky="ew")
        heading(cmp_card, "Model comparison", COLORS["card"]).pack(anchor="w")
        self.cmp_host = tk.Frame(cmp_card, bg=COLORS["card"], height=340)
        self.cmp_host.pack(fill="both", expand=True)

    def refresh(self):
        m = self.ctx.metrics
        if not m:
            self.best_lbl.configure(text="")
            self.method_lbl.configure(text="")
            fill_table(self.table, [])
            return
        ok = {n: v for n, v in m["models"].items() if "error" not in v}
        self.best_lbl.configure(text=f"Best-performing model: {m['best_model']}")
        crit = ("cross-validated macro F1 on the training split" if m["selection_criterion"] == "cv_f1_macro_mean"
                else "macro F1 on the test split (cross-validation was not possible)")
        sp = m["split"]
        self.method_lbl.configure(text=(
            f"Selected by {crit}; accuracy alone is not used. Training rows: {sp['train_rows']}, test rows: "
            f"{sp['test_rows']}, stratified split: {'yes' if sp['stratified'] else 'no'}. Trained {m['created_at']}."))
        rows = []
        for n, v in ok.items():
            cv = f"{v['cv_f1_macro_mean']:.3f}" if v["cv_f1_macro_mean"] is not None else "n/a"
            rows.append((n + (" *" if n == m["best_model"] else ""), f"{v['accuracy']:.3f}",
                         f"{v['precision_macro']:.3f}", f"{v['recall_macro']:.3f}",
                         f"{v['f1_macro']:.3f}", f"{v['f1_weighted']:.3f}", cv))
        for n, v in m["models"].items():
            if "error" in v:
                rows.append((n, "failed", "", "", "", "", v["error"][:40]))
        fill_table(self.table, rows)
        self.combo.configure(values=list(ok))
        self.sel.set(m["best_model"])
        self.show_detail()
        embed_figure(self.cmp_host, analytics.fig_model_comparison(m))

    def show_detail(self):
        m = self.ctx.metrics
        name = self.sel.get()
        if not m or name not in m["models"]:
            return
        v = m["models"][name]
        rep = v["classification_report"]
        lines = [f"{'class':<14}{'precision':>10}{'recall':>9}{'f1':>8}{'support':>9}"]
        for cls in m["classes"]:
            r = rep[cls]
            lines.append(f"{cls:<14}{r['precision']:>10.2f}{r['recall']:>9.2f}{r['f1-score']:>8.2f}{int(r['support']):>9}")
        lines.append("")
        for key in ("macro avg", "weighted avg"):
            r = rep[key]
            lines.append(f"{key:<14}{r['precision']:>10.2f}{r['recall']:>9.2f}{r['f1-score']:>8.2f}{int(r['support']):>9}")
        lines.append(f"\naccuracy: {v['accuracy']:.3f}")
        self.report.configure(state="normal")
        self.report.delete("1.0", "end")
        self.report.insert("1.0", "\n".join(lines))
        self.report.configure(state="disabled")
        embed_figure(self.cm_host, analytics.fig_confusion_matrix(
            v["confusion_matrix"], m["classes"], f"Confusion matrix - {name}"))
