import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from src.config import REPORTS_DIR
from src.database import HistoryError
from src.report_generator import ReportError, generate_prediction_pdf
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, WrapLabel, fill_table, heading, make_table


def export_pdf_dialog(app, record: dict) -> None:
    """Ask where to save and write a PDF report for ``record``."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = record["timestamp"].replace(":", "").replace("-", "").replace("T", "_")
    path = filedialog.asksaveasfilename(
        title="Save PDF report", defaultextension=".pdf", initialdir=str(REPORTS_DIR),
        initialfile=f"fertilizer_report_{stamp}.pdf", filetypes=[("PDF files", "*.pdf")])
    if not path:
        return
    try:
        generate_prediction_pdf(path, record)
        messagebox.showinfo("Report saved", f"PDF report saved to:\n{path}")
    except ReportError as exc:
        messagebox.showerror("Report failed", str(exc))


def open_folder(path) -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            os.system(f'open "{path}"')
        else:
            os.system(f'xdg-open "{path}"')
    except OSError as exc:
        messagebox.showerror("Open folder", str(exc))


class ReportsPage(BasePage):
    title = "Reports"
    subtitle = "Export prediction history to CSV or create a PDF recommendation report"
    needs_model = False

    def build(self):
        csv_card = Card(self.body)
        csv_card.grid(row=0, column=0, sticky="ew", pady=(4, 10))
        heading(csv_card, "CSV prediction history", COLORS["card"]).pack(anchor="w")
        WrapLabel(csv_card, bg=COLORS["card"], text="Exports every saved prediction to a CSV file that opens in Excel.").pack(fill="x", pady=4)
        ttk.Button(csv_card, text="Export history to CSV", style="Accent.TButton",
                   command=self.export_csv).pack(anchor="w")

        pdf_card = Card(self.body)
        pdf_card.grid(row=1, column=0, sticky="ew")
        heading(pdf_card, "PDF recommendation report", COLORS["card"]).pack(anchor="w")
        WrapLabel(pdf_card, bg=COLORS["card"], text="Select a saved prediction (most recent 100 shown) and generate its PDF report.").pack(fill="x", pady=4)
        cols = ("ID", "Date/Time", "Crop", "Fertilizer", "Model")
        frame, self.table = make_table(pdf_card, cols, widths={"ID": 50, "Date/Time": 150, "Crop": 100,
                                                                "Fertilizer": 100, "Model": 150}, height=8)
        frame.pack(fill="x", pady=(0, 8))
        row = tk.Frame(pdf_card, bg=COLORS["card"])
        row.pack(fill="x")
        ttk.Button(row, text="Generate PDF for selected", style="Accent.TButton", command=self.pdf_selected).pack(side="left")
        ttk.Button(row, text="Open reports folder", style="Secondary.TButton",
                   command=lambda: (REPORTS_DIR.mkdir(parents=True, exist_ok=True), open_folder(REPORTS_DIR))).pack(side="left", padx=8)

    def refresh(self):
        rows = []
        if self.ctx.db is not None:
            try:
                rows = self.ctx.db.list(limit=100)
            except HistoryError as exc:
                messagebox.showerror("Database error", str(exc))
        fill_table(self.table, [(r["id"], r["timestamp"].replace("T", " "), r["crop_type"],
                                 r["fertilizer"], r["model_name"] or "") for r in rows],
                   iids=[r["id"] for r in rows])

    def export_csv(self):
        from .history_page import export_history_dialog
        export_history_dialog(self.app)

    def pdf_selected(self):
        sel = self.table.selection()
        if not sel:
            messagebox.showinfo("PDF report", "Select a prediction from the list first.")
            return
        try:
            record = self.ctx.db.get(int(sel[0]))
        except HistoryError as exc:
            messagebox.showerror("Database error", str(exc))
            return
        if record:
            export_pdf_dialog(self.app, record)
