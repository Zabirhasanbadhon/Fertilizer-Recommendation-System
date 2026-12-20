import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from src.config import REPORTS_DIR
from src.database import HistoryError
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, fill_table, make_table

COLS = ("ID", "Date/Time", "Crop", "Soil", "Temp", "Humidity", "Moisture", "N", "P", "K",
        "Fertilizer", "Model", "Confidence")


class HistoryPage(BasePage):
    title = "Prediction History"
    subtitle = "Search, filter, delete and export saved recommendations"
    needs_model = False

    def build(self):
        bar = Card(self.body)
        bar.grid(row=0, column=0, sticky="ew", pady=(4, 10))
        self.search = tk.StringVar()
        self.crop = tk.StringVar()
        self.fert = tk.StringVar()
        tk.Label(bar, text="Search", bg=COLORS["card"], font=FONTS["bold"]).grid(row=0, column=0, sticky="w")
        e = ttk.Entry(bar, textvariable=self.search, width=24)
        e.grid(row=1, column=0, padx=(0, 10))
        e.bind("<Return>", lambda _e: self.load())
        tk.Label(bar, text="Crop", bg=COLORS["card"], font=FONTS["bold"]).grid(row=0, column=1, sticky="w")
        self.crop_cb = ttk.Combobox(bar, textvariable=self.crop, state="readonly", width=16)
        self.crop_cb.grid(row=1, column=1, padx=(0, 10))
        tk.Label(bar, text="Fertilizer", bg=COLORS["card"], font=FONTS["bold"]).grid(row=0, column=2, sticky="w")
        self.fert_cb = ttk.Combobox(bar, textvariable=self.fert, state="readonly", width=16)
        self.fert_cb.grid(row=1, column=2, padx=(0, 10))
        ttk.Button(bar, text="Apply", style="Accent.TButton", command=self.load).grid(row=1, column=3, padx=2)
        ttk.Button(bar, text="Reset", style="Secondary.TButton", command=self.reset).grid(row=1, column=4, padx=2)

        card = Card(self.body)
        card.grid(row=1, column=0, sticky="nsew")
        widths = {c: 70 for c in COLS}
        widths.update({"Date/Time": 140, "Fertilizer": 90, "Model": 120, "Crop": 90})
        frame, self.table = make_table(card, COLS, widths=widths, height=14)
        frame.pack(fill="both", expand=True)
        self.count_lbl = tk.Label(card, bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["muted"], anchor="w")
        self.count_lbl.pack(fill="x", pady=(6, 0))
        btns = tk.Frame(card, bg=COLORS["card"])
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="Delete selected", style="Danger.TButton", command=self.delete_selected).pack(side="left")
        ttk.Button(btns, text="Clear all history", style="Danger.TButton", command=self.clear_all).pack(side="left", padx=8)
        ttk.Button(btns, text="Export to CSV", style="Secondary.TButton", command=self.export).pack(side="right")

    def _filters(self):
        return {"search": self.search.get(), "crop": self.crop.get(), "fertilizer": self.fert.get()}

    def reset(self):
        self.search.set("")
        self.crop.set("")
        self.fert.set("")
        self.load()

    def refresh(self):
        db = self.ctx.db
        if db is None:
            self.count_lbl.configure(text="History database is unavailable.")
            return
        try:
            self.crop_cb.configure(values=[""] + db.distinct("crop_type"))
            self.fert_cb.configure(values=[""] + db.distinct("fertilizer"))
        except HistoryError as exc:
            messagebox.showerror("Database error", str(exc))
        self.load()

    def load(self):
        if self.ctx.db is None:
            return
        try:
            rows = self.ctx.db.list(**self._filters())
        except HistoryError as exc:
            messagebox.showerror("Database error", str(exc))
            return
        data = [(r["id"], r["timestamp"].replace("T", " "), r["crop_type"], r["soil_type"],
                 f"{r['temperature']:g}", f"{r['humidity']:g}", f"{r['moisture']:g}",
                 f"{r['nitrogen']:g}", f"{r['phosphorus']:g}", f"{r['potassium']:g}",
                 r["fertilizer"], r["model_name"] or "",
                 f"{r['confidence']:.1%}" if r["confidence"] is not None else "n/a") for r in rows]
        fill_table(self.table, data, iids=[r["id"] for r in rows])
        self.count_lbl.configure(text=f"{len(rows)} record(s) shown")

    def delete_selected(self):
        sel = self.table.selection()
        if not sel:
            messagebox.showinfo("Delete", "Select a record first.")
            return
        if messagebox.askyesno("Delete record", "Delete the selected record permanently?"):
            try:
                self.ctx.db.delete(int(sel[0]))
            except HistoryError as exc:
                messagebox.showerror("Database error", str(exc))
            self.app.notify_data_changed()

    def clear_all(self):
        confirm_clear_history(self.app)

    def export(self):
        export_history_dialog(self.app, **self._filters())


def confirm_clear_history(app) -> None:
    if app.ctx.db is None:
        messagebox.showerror("Database", "History database is unavailable.")
        return
    if messagebox.askyesno("Clear history", "Permanently delete ALL prediction history?\nThis cannot be undone."):
        try:
            app.ctx.db.clear()
            messagebox.showinfo("Clear history", "Prediction history cleared.")
        except HistoryError as exc:
            messagebox.showerror("Database error", str(exc))
        app.notify_data_changed()


def export_history_dialog(app, **filters) -> None:
    if app.ctx.db is None:
        messagebox.showerror("Export", "History database is unavailable.")
        return
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    path = filedialog.asksaveasfilename(
        title="Export history to CSV", defaultextension=".csv", initialdir=str(REPORTS_DIR),
        initialfile="prediction_history.csv", filetypes=[("CSV files", "*.csv")])
    if not path:
        return
    try:
        n = app.ctx.db.export_csv(path, **filters)
        messagebox.showinfo("Export", f"Exported {n} record(s) to:\n{path}")
    except HistoryError as exc:
        messagebox.showerror("Export failed", str(exc))
