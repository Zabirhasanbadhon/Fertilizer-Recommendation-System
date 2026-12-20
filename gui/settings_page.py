import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from src.config import APP_VERSION
from .history_page import confirm_clear_history, export_history_dialog
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, WrapLabel, heading


class SettingsPage(BasePage):
    title = "Settings"
    subtitle = "Dataset, model and database information, plus maintenance actions"
    needs_model = False

    def build(self):
        self.info_labels = {}
        for key, title in (("dataset", "Dataset information"), ("model", "Model information"),
                           ("db", "Database information"), ("app", "Application")):
            card = Card(self.body)
            card.grid(row=len(self.info_labels), column=0, sticky="ew", pady=(4, 6))
            heading(card, title, COLORS["card"]).pack(anchor="w")
            lbl = WrapLabel(card, bg=COLORS["card"])
            lbl.pack(fill="x", pady=(4, 0))
            self.info_labels[key] = lbl

        act = Card(self.body)
        act.grid(row=4, column=0, sticky="ew", pady=(4, 6))
        heading(act, "Actions", COLORS["card"]).pack(anchor="w", pady=(0, 6))
        row = tk.Frame(act, bg=COLORS["card"])
        row.pack(fill="x")
        self.retrain_btn = ttk.Button(row, text="Retrain model", style="Accent.TButton", command=self.retrain)
        self.retrain_btn.pack(side="left")
        ttk.Button(row, text="Export data (CSV)", style="Secondary.TButton",
                   command=lambda: export_history_dialog(self.app)).pack(side="left", padx=8)
        ttk.Button(row, text="Clear prediction history", style="Danger.TButton",
                   command=lambda: confirm_clear_history(self.app)).pack(side="left")
        self.status = WrapLabel(act, fg=COLORS["muted"], bg=COLORS["card"])
        self.status.pack(fill="x", pady=(8, 0))
        self._queue = queue.Queue()

    def refresh(self):
        ctx = self.ctx
        rep = ctx.dataset_report
        if ctx.df is not None:
            self.info_labels["dataset"].configure(text=(
                f"File: {rep.get('path')}\nRows: {rep.get('rows_raw')} raw → {rep.get('rows_clean')} after cleaning "
                f"(duplicates removed: {rep.get('duplicates_removed')}, missing/non-numeric removed: "
                f"{rep.get('rows_removed_missing_or_non_numeric')}, invalid removed: {rep.get('rows_removed_invalid_values')})\n"
                f"Fertilizer classes: {', '.join(rep.get('classes', []))}"))
        else:
            self.info_labels["dataset"].configure(text=f"Dataset not loaded.\n{ctx.status_message}")
        m = ctx.metrics
        if m:
            self.info_labels["model"].configure(text=(
                f"Best model: {m['best_model']}\nTrained: {m['created_at']}\nSaved at: {ctx.model_path}\n"
                f"Metrics file: {ctx.metrics_path}\nscikit-learn version at training: {m['sklearn_version']}"))
        else:
            self.info_labels["model"].configure(text="No trained model available.")
        try:
            n = ctx.db.count() if ctx.db else "unavailable"
        except Exception as exc:
            n = f"error ({exc})"
        self.info_labels["db"].configure(text=f"Database file: {ctx.db_path}\nSaved predictions: {n}")
        self.info_labels["app"].configure(text=f"Version {APP_VERSION}")

    def retrain(self):
        if not messagebox.askyesno("Retrain model", "Reload the dataset and retrain all models?\nThis may take a moment."):
            return
        self.retrain_btn.state(["disabled"])
        self.status.configure(text="Retraining... please wait.")

        def work():
            try:
                self.ctx.retrain(progress=lambda msg: self._queue.put(("progress", msg)))
                self._queue.put(("done", None))
            except Exception as exc:
                self._queue.put(("error", str(exc)))

        threading.Thread(target=work, daemon=True).start()
        self.after(150, self._poll)

    def _poll(self):
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "progress":
                    self.status.configure(text=payload)
                elif kind == "done":
                    self.retrain_btn.state(["!disabled"])
                    ok = self.ctx.model_ready
                    self.status.configure(text="Retraining finished." if ok else self.ctx.status_message)
                    (messagebox.showinfo if ok else messagebox.showerror)(
                        "Retrain model", "Model retrained and saved." if ok else self.ctx.status_message)
                    self.app.notify_data_changed()
                    return
                else:
                    self.retrain_btn.state(["!disabled"])
                    self.status.configure(text=f"Retraining failed: {payload}")
                    messagebox.showerror("Retrain model", payload)
                    return
        except queue.Empty:
            pass
        self.after(150, self._poll)
