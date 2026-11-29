"""Exportacion a PDF con reportlab (sin dependencias del sistema)."""

from __future__ import annotations

import io
from typing import List

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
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
FORMAL_TITLE = ParagraphStyle("titulo_institucional", parent=TITLE, alignment=TA_CENTER)
FORMAL_SUBTITLE = ParagraphStyle("subtitulo_institucional", parent=SUBTITLE, alignment=TA_CENTER)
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
    # Las fuentes estandar de reportlab no tienen el signo menos tipografico (U+2212).
    return (str(text).replace("−", "-").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace("\n", "<br/>"))


def _table(block: dict, width: float, formal: bool = False) -> Table:
    columns = block["columns"]
    header = [Paragraph(f"<b>{_escape(c['label'])}</b>", HEAD) for c in columns]
    data: List[list] = [header]
    styles = []

    for index, row in enumerate(block["rows"], start=1):
        kind = row.get("_kind", "detalle")
        unit = row.get("_unit")
        cells = []
        for column in columns:
            raw = row.get(column["key"])
            value_type = row.get("_types", {}).get(column["key"], column["type"])
            # Encabezado de grupo: sin importe, celda vacia (no "N/D").
            text = ("" if kind == "grupo" and raw is None
                    else fmt_cell(raw, value_type, unit))
            style = CELL_RIGHT if column.get("align") == "right" else CELL
            prefix = ""
            if kind in ("total", "subtotal") or (kind == "grupo"):
                prefix = "b"
            content = _escape(text).replace("    ", "&nbsp;&nbsp;&nbsp;&nbsp;")
            if prefix:
                content = f"<b>{content}</b>"
            cells.append(Paragraph(content, style))
            fill = (row.get("_fills") or {}).get(column["key"])
            if fill:
                position = columns.index(column)
                styles.append(("BACKGROUND", (position, index), (position, index),
                               colors.HexColor("#" + fill)))
        data.append(cells)
        if kind in ("total", "subtotal"):
            styles.append(("BACKGROUND", (0, index), (-1, index), colors.HexColor("#F3F4F6")))
            if formal:
                styles.append(("LINEABOVE", (0, index), (-1, index), 0.6, colors.HexColor("#64748B")))
        elif kind == "grupo":
            styles.append(("BACKGROUND", (0, index), (-1, index), colors.HexColor("#E5E7EB")))

    text_columns = sum(1 for c in columns if c["type"] == "text")
    numeric_columns = len(columns) - text_columns
    has_income_amount = any(c["type"] == "income_money" for c in columns)
    numeric_width = min((37 if has_income_amount else 26) * mm, width / max(len(columns), 1))
    remaining = width - numeric_width * numeric_columns
    text_width = remaining / text_columns if text_columns else 0
    col_widths = [
        text_width if c["type"] == "text" else numeric_width for c in columns
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("LINEBELOW" if formal else "GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D1D5DB")),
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
    formal = bool(report.get("company"))
    if formal:
        story = [Paragraph(_escape(report["company"]), FORMAL_SUBTITLE),
                 Paragraph(_escape(report["title"]), FORMAL_TITLE),
                 Paragraph(_escape(report["subtitle"]), FORMAL_SUBTITLE)]
        if report.get("method"):
            story.append(Paragraph(_escape(report["method"]), FORMAL_SUBTITLE))
        story.append(Paragraph(_escape(report["currency"]), FORMAL_SUBTITLE))
    else:
        story = [Paragraph(_escape(report["title"]), TITLE),
                 Paragraph(_escape(report["subtitle"]), SUBTITLE)]
    if report.get("scenario"):
        story.append(Paragraph("Escenario: " + _escape(report["scenario"]), SUBTITLE))
    if report.get("approval_status"):
        story.append(Paragraph(_escape(report["approval_status"]), SUBTITLE))
    story.append(Paragraph(
        f"Calculado: {_escape(report['calculated_at'])} | versión de cálculo "
        f"{_escape(report['calc_version'])}", SUBTITLE))
    if report["provisional"]:
        story.append(Paragraph(
            "<b>REPORTE PROVISIONAL.</b> " + _escape(report["provisional_message"]), WARNING))
    for warning in report["warnings"]:
        story.append(Paragraph(_escape(warning), WARNING))
    story.append(Spacer(1, 6))

    compact = bool(report.get("compacto"))
    for index, block in enumerate(report["blocks"]):
        parts = [] if formal and index == 0 else [Paragraph(_escape(block["title"]), SECTION)]
        if block["rows"]:
            parts.append(_table(block, width, formal))
        parts.extend(Paragraph(_escape(note), NOTE) for note in block["notes"])
        if formal:
            if index and index < len(report["blocks"]) - 1:
                story.append(Spacer(1, 10))
                story.append(KeepTogether(parts))
                continue
            if index:
                story.append(PageBreak())
            story.extend(parts)
            continue
        if not compact:
            # Un bloque por pagina (comportamiento original de los demas modulos).
            if index:
                story.append(PageBreak())
            story.extend(parts)
            continue
        # Modo compacto: los bloques se suceden en la misma pagina. Titulo, tabla y
        # notas se mantienen juntos; si no caben, el bloque pasa a la pagina
        # siguiente y una tabla mas larga que una pagina se divide repitiendo su
        # encabezado.
        if index:
            story.append(Spacer(1, 8))
        story.append(KeepTogether(parts))

    document.build(story)
    return stream.getvalue()
