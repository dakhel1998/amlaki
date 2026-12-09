"""Excel and PDF rendering of report tables."""
import io
from datetime import date
from decimal import Decimal

from django.template.loader import render_to_string
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def _fmt(value, typ, lang):
    if value is None or value == "":
        return ""
    if typ == "money":
        return f"{Decimal(value):,.2f}"
    if typ == "pct":
        return f"{Decimal(value):.1f}%"
    if typ == "date" and isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    return str(value)


def to_xlsx(report: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = report["key"][:31]
    ws.sheet_view.rightToLeft = report.get("lang") != "en"
    cols = report["columns"]
    n = len(cols)
    thin = Side(style="thin", color="D1D5DB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.cell(row=1, column=1, value=report["title"]).font = Font(size=14, bold=True)
    ws.cell(row=2, column=1, value=report.get("subtitle", "")).font = Font(size=10, color="6B7280")
    header_row = 4
    for j, col in enumerate(cols, start=1):
        cell = ws.cell(row=header_row, column=j, value=col["label"])
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1E3A5F")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border

    r = header_row
    for row in report["rows"]:
        r += 1
        for j, col in enumerate(cols, start=1):
            v = row.get(col["key"])
            if col["type"] == "money" and v not in (None, ""):
                v = float(Decimal(v))  # Excel cell value only; computations were done in Decimal
            elif col["type"] == "pct" and v not in (None, ""):
                v = float(Decimal(v)) / 100
            cell = ws.cell(row=r, column=j, value=v)
            cell.border = border
            if col["type"] == "money":
                cell.number_format = "#,##0.00"
            elif col["type"] == "pct":
                cell.number_format = "0.0%"
            elif col["type"] == "date":
                cell.number_format = "DD/MM/YYYY"

    totals = report.get("totals") or {}
    if totals and report["rows"]:
        r += 1
        ws.cell(row=r, column=1, value="الإجمالي" if report.get("lang") != "en" else "Total").font = Font(bold=True)
        for j, col in enumerate(cols, start=1):
            if j == 1 or col["key"] not in totals:
                continue
            v = totals[col["key"]]
            if col["type"] in ("money",):
                v = float(Decimal(v))
            elif col["type"] == "pct":
                v = float(Decimal(v)) / 100
            cell = ws.cell(row=r, column=j, value=v)
            cell.font = Font(bold=True)
            cell.number_format = "#,##0.00" if col["type"] == "money" else ("0.0%" if col["type"] == "pct" else "General")
        for j in range(1, n + 1):
            ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor="F3F4F6")
            ws.cell(row=r, column=j).border = border

    for note in report.get("notes", []):
        r += 2
        ws.cell(row=r, column=1, value=note).font = Font(italic=True, color="6B7280")

    for j, col in enumerate(cols, start=1):
        width = max([len(str(col["label"]))] + [len(_fmt(row.get(col["key"]), col["type"], "ar"))
                                                 for row in report["rows"][:200]]) + 4
        ws.column_dimensions[get_column_letter(j)].width = min(max(width, 10), 45)
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def to_html(report: dict, auto_print=False) -> str:
    cols = report["columns"]
    rows = [
        [(_fmt(row.get(c["key"]), c["type"], report.get("lang")), c["type"] in ("money", "pct", "int")) for c in cols]
        for row in report["rows"]
    ]
    totals = report.get("totals") or {}
    total_cells = None
    if totals and rows:
        total_cells = [
            _fmt(totals.get(c["key"]), c["type"], report.get("lang")) if c["key"] in totals and i else ""
            for i, c in enumerate(cols)
        ]
        total_cells[0] = "الإجمالي" if report.get("lang") != "en" else "Total"
    return render_to_string("estate/report_pdf.html", {
        "report": report, "cols": cols, "rows": rows, "total_cells": total_cells,
        "rtl": report.get("lang") != "en", "auto_print": auto_print,
    })


def to_pdf(report: dict):
    """Return PDF bytes, or None when WeasyPrint is unavailable (e.g. local Windows dev)."""
    try:
        from weasyprint import HTML  # noqa: WPS433 - optional heavy dependency
    except Exception:  # pragma: no cover
        return None
    return HTML(string=to_html(report)).write_pdf()
