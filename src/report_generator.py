"""PDF report generation with ReportLab (CSV export lives in database.py)."""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .config import APP_NAME, DISCLAIMER
from .fertilizer_info import get_fertilizer_info

logger = logging.getLogger(__name__)
GREEN = colors.HexColor("#1B5E20")


class ReportError(Exception):
    """Raised when a PDF could not be written."""


def _table(rows, widths):
    t = Table(rows, colWidths=widths)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D8C5")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF3E8")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
    ]))
    return t


def generate_prediction_pdf(path: Path | str, record: dict) -> Path:
    """Create a PDF report for one prediction record (as stored in history)."""
    path = Path(path)
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.5, leading=13)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=GREEN, spaceBefore=10)
    title = ParagraphStyle("title", parent=styles["Title"], textColor=GREEN)
    P = lambda text, st=body: Paragraph(escape(str(text)), st)  # noqa: E731

    info = get_fertilizer_info(record["fertilizer"])
    conf = record.get("confidence")
    conf_text = f"{conf:.1%} (model confidence, not a guarantee)" if conf is not None else "Not available for this model"

    story = [
        P(APP_NAME, title), P("Fertilizer Recommendation Report", styles["Heading3"]),
        P(f"Prediction date/time: {record['timestamp']}"),
        P(f"Report generated: {datetime.now():%Y-%m-%d %H:%M:%S}"),
        Spacer(1, 6), P("Soil and crop information", h2),
        _table([
            ["Crop type", record["crop_type"]], ["Soil type", record["soil_type"]],
            ["Nitrogen (N)", f"{record['nitrogen']:g} (dataset units)"],
            ["Phosphorus (P)", f"{record['phosphorus']:g} (dataset units)"],
            ["Potassium (K)", f"{record['potassium']:g} (dataset units)"],
            ["Soil moisture", f"{record['moisture']:g} %"],
            ["Temperature", f"{record['temperature']:g} C"],
            ["Humidity", f"{record['humidity']:g} %"],
        ], [5 * cm, 11 * cm]),
        P("Model recommendation", h2),
        _table([
            ["Recommended fertilizer", record["fertilizer"]],
            ["Model", record.get("model_name") or "-"], ["Confidence", conf_text],
        ], [5 * cm, 11 * cm]),
        P("General fertilizer information (reference, not part of the prediction)", h2),
        _table([
            ["Composition", Paragraph(escape(info["composition"]), body)],
            ["Common use", Paragraph(escape(info["use"]), body)],
            ["Crop information", Paragraph(escape(info["crop_info"]), body)],
            ["Application", Paragraph(escape(info["considerations"]), body)],
            ["Safety", Paragraph(escape(info["safety"]), body)],
            ["References", Paragraph("<br/>".join(escape(r) for r in info["references"]), body)],
        ], [5 * cm, 11 * cm]),
        P("Disclaimer", h2), P(DISCLAIMER),
    ]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        SimpleDocTemplate(str(path), pagesize=A4, title="Fertilizer Recommendation Report",
                          leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                          bottomMargin=2 * cm).build(story)
    except (OSError, ValueError) as exc:
        logger.exception("PDF generation failed")
        raise ReportError(f"Could not create the PDF: {exc}") from exc
    return path
