"""Exportacion a Excel (.xlsx) con openpyxl."""

from __future__ import annotations

import io
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .fmt import numeric_for_excel

MONEY_FORMAT = '#,##0.00;(#,##0.00)'
UPA_FORMAT = '#,##0.00####;(#,##0.00####)'
PERCENT_FORMAT = '#,##0.00"%"'
POINTS_FORMAT = '#,##0.00" pp";-#,##0.00" pp"'
HEADER_FILL = PatternFill("solid", fgColor="1F2937")
TITLE_FONT = Font(bold=True, size=13, color="111827")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TOTAL_FONT = Font(bold=True)
GROUP_FONT = Font(bold=True, italic=True)
THIN = Side(style="thin", color="D1D5DB")


def _sheet_title(text: str, used: set) -> str:
    clean = re.sub(r"[\[\]\*/\\\?:]", " ", text)[:31].strip() or "Hoja"
    candidate = clean
    index = 2
    while candidate in used:
        suffix = f" {index}"
        candidate = clean[: 31 - len(suffix)] + suffix
        index += 1
    used.add(candidate)
    return candidate


def render(report: dict) -> bytes:
    workbook = Workbook()
    workbook.remove(workbook.active)
    used_titles: set = set()

    for position, block in enumerate(report["blocks"], start=1):
        sheet = workbook.create_sheet(_sheet_title(f"{position}. {block['title']}", used_titles))
        row_index = 1

        if report.get("company"):
            heading = (report["company"], report["title"], report["subtitle"],
                       report.get("method"), report["currency"])
            for item in filter(None, heading):
                sheet.merge_cells(start_row=row_index, start_column=1, end_row=row_index,
                                  end_column=len(block["columns"]))
                cell = sheet.cell(row=row_index, column=1, value=item)
                cell.alignment = Alignment(horizontal="center")
                if row_index <= 2:
                    cell.font = TITLE_FONT
                row_index += 1
        else:
            sheet.cell(row=row_index, column=1, value=report["title"]).font = TITLE_FONT
            row_index += 1
            sheet.cell(row=row_index, column=1, value=report["subtitle"])
            row_index += 1
        if report.get("scenario"):
            sheet.cell(row=row_index, column=1, value=f"Escenario: {report['scenario']}")
            row_index += 1
        if report.get("approval_status"):
            sheet.cell(row=row_index, column=1, value=report["approval_status"])
            row_index += 1
        sheet.cell(row=row_index, column=1,
                   value=f"Calculado: {report['calculated_at']} | versión {report['calc_version']}")
        row_index += 1
        if report["provisional"]:
            cell = sheet.cell(row=row_index, column=1,
                              value="REPORTE PROVISIONAL - " + report["provisional_message"])
            cell.font = Font(bold=True, color="B45309")
            row_index += 1
        for warning in report["warnings"]:
            sheet.cell(row=row_index, column=1, value=warning)
            row_index += 1
        row_index += 1

        if not report.get("company") or position > 1:
            sheet.cell(row=row_index, column=1, value=block["title"]).font = TITLE_FONT
            row_index += 2

        header_row = row_index
        for column_index, column in enumerate(block["columns"], start=1):
            cell = sheet.cell(row=header_row, column=column_index, value=column["label"])
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            cell.alignment = Alignment(horizontal=column.get("align", "left"), wrap_text=True)
            cell.border = Border(bottom=THIN)
        row_index += 1

        for row in block["rows"]:
            kind = row.get("_kind", "detalle")
            unit = row.get("_unit")
            for column_index, column in enumerate(block["columns"], start=1):
                raw = row.get(column["key"])
                column_type = row.get("_types", {}).get(column["key"], column["type"])
                cell = sheet.cell(row=row_index, column=column_index)
                if column_type in ("money", "income_money", "upa", "formal_upa", "integer",
                                    "percent", "ratio", "number", "unit", "unit_points"):
                    numeric = numeric_for_excel(raw, column_type, unit)
                    effective = column_type
                    if column_type in ("unit", "unit_points"):
                        effective = "percent" if unit == "porcentaje" else "ratio"
                    if numeric is None and isinstance(raw, str) and raw:
                        # Motivo de N/D (por ejemplo "N/D — datos insuficientes").
                        cell.value = raw
                    else:
                        cell.value = numeric
                    if effective == "integer":
                        cell.number_format = "#,##0"
                    elif column_type == "unit_points" and effective == "percent":
                        cell.number_format = POINTS_FORMAT
                    elif effective == "upa":
                        cell.number_format = UPA_FORMAT
                    else:
                        cell.number_format = (
                            PERCENT_FORMAT if effective == "percent" else MONEY_FORMAT)
                    cell.alignment = Alignment(horizontal="right")
                else:
                    cell.value = raw if raw is not None else ""
                    cell.alignment = Alignment(horizontal=column.get("align", "left"),
                                               wrap_text=True, vertical="top")
                if kind in ("total", "subtotal"):
                    cell.font = TOTAL_FONT
                    if report.get("company"):
                        cell.border = Border(top=THIN, bottom=THIN if kind == "total" else None)
                elif kind == "grupo":
                    cell.font = GROUP_FONT
                fill = (row.get("_fills") or {}).get(column["key"])
                if fill:
                    cell.fill = PatternFill("solid", fgColor=fill)
            row_index += 1

        if block["notes"]:
            row_index += 1
            for note in block["notes"]:
                sheet.cell(row=row_index, column=1, value=note)
                row_index += 1

        widths = {}
        for column_index, column in enumerate(block["columns"], start=1):
            widths[column_index] = max(14, min(52, len(column["label"]) + 4))
        for row in block["rows"]:
            for column_index, column in enumerate(block["columns"], start=1):
                value = row.get(column["key"])
                if isinstance(value, str):
                    widths[column_index] = max(widths[column_index],
                                               min(60, len(value) + 2))
        for column_index, width in widths.items():
            sheet.column_dimensions[get_column_letter(column_index)].width = width
        sheet.freeze_panes = sheet.cell(row=header_row + 1, column=1)

    stream = io.BytesIO()
    workbook.save(stream)
    return stream.getvalue()
