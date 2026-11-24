"""Exportacion a PDF con reportlab (sin dependencias del sistema)."""

from __future__ import annotations

import io
from typing import List

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .fmt import fmt_cell

BASE = getSampleStyleSheet()
TITLE = ParagraphStyle("titulo", parent=BASE["Title"], fontSize=15, spaceAfter=4,
                       alignment=TA_LEFT)
SUBTITLE = ParagraphStyle("subtitulo", parent=BASE["Normal"], fontSize=9.5,
                          textColor=colors.HexColor("#374151"), spaceAfter=2)
WARNING = ParagraphStyle("alerta", parent=BASE["Normal"], fontSize=9,
                         textColor=colors.HexColor("#92400E"), spaceAfter=2)
SECTION = ParagraphStyle("seccion", parent=BASE["Heading2"], fontSize=11.5, spaceBefore=8,
                         spaceAfter=4)
CELL = ParagraphStyle("celda", parent=BASE["Normal"], fontSize=7.4, leading=9)
CELL_RIGHT = ParagraphStyle("celda_der", parent=CELL, alignment=2)
HEAD = ParagraphStyle("encabezado", parent=BASE["Normal"], fontSize=7.6, leading=9,
                      textColor=colors.white)
NOTE = ParagraphStyle("nota", parent=BASE["Normal"], fontSize=7.6,
                      textColor=colors.HexColor("#4B5563"), spaceBefore=2)


def _escape(text: str) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("\n", "<br/>"))


def _table(block: dict, width: float) -> Table:
    columns = block["columns"]
    header = [Paragraph(f"<b>{_escape(c['label'])}</b>", HEAD) for c in columns]
    data: List[list] = [header]
    styles = []

    for index, row in enumerate(block["rows"], start=1):
        kind = row.get("_kind", "detalle")
        unit = row.get("_unit")
        cells = []
        for column in columns:
            text = fmt_cell(row.get(column["key"]), column["type"], unit)
            style = CELL_RIGHT if column.get("align") == "right" else CELL
            prefix = ""
            if kind in ("total", "subtotal") or (kind == "grupo"):
                prefix = "b"
            content = _escape(text).replace("    ", "&nbsp;&nbsp;&nbsp;&nbsp;")
            if prefix:
                content = f"<b>{content}</b>"
            cells.append(Paragraph(content, style))
        data.append(cells)
        if kind in ("total", "subtotal"):
            styles.append(("BACKGROUND", (0, index), (-1, index), colors.HexColor("#F3F4F6")))
        elif kind == "grupo":
            styles.append(("BACKGROUND", (0, index), (-1, index), colors.HexColor("#E5E7EB")))

    text_columns = sum(1 for c in columns if c["type"] == "text")
    numeric_columns = len(columns) - text_columns
    numeric_width = min(26 * mm, width / max(len(columns), 1))
    remaining = width - numeric_width * numeric_columns
    text_width = remaining / text_columns if text_columns else 0
    col_widths = [
        text_width if c["type"] == "text" else numeric_width for c in columns
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D1D5DB")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ] + styles))
    return table


def render(report: dict) -> bytes:
    stream = io.BytesIO()
    document = SimpleDocTemplate(
        stream, pagesize=landscape(letter),
        leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
        title=f"{report['title']} - {report['subtitle']}",
        author="Sistema de analisis financiero Altamira",
    )
    width = document.width
    story = [
        Paragraph(_escape(report["title"]), TITLE),
        Paragraph(_escape(report["subtitle"]), SUBTITLE),
    ]
    if report.get("scenario"):
        story.append(Paragraph("Escenario: " + _escape(report["scenario"]), SUBTITLE))
    story.append(Paragraph(
        f"Calculado: {_escape(report['calculated_at'])} | version de calculo "
        f"{_escape(report['calc_version'])}", SUBTITLE))
    if report["provisional"]:
        story.append(Paragraph(
            "<b>REPORTE PROVISIONAL.</b> " + _escape(report["provisional_message"]), WARNING))
    for warning in report["warnings"]:
        story.append(Paragraph(_escape(warning), WARNING))
    story.append(Spacer(1, 6))

    for index, block in enumerate(report["blocks"]):
        if index:
            story.append(PageBreak())
        story.append(Paragraph(_escape(block["title"]), SECTION))
        if block["rows"]:
            story.append(_table(block, width))
        for note in block["notes"]:
            story.append(Paragraph(_escape(note), NOTE))

    document.build(story)
    return stream.getvalue()
