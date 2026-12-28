"""Reusable binary report renderers for CSV, Excel (.xlsx), and PDF exports."""

import csv
import io
from datetime import UTC, datetime
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _stringify_cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def export_csv_bytes(headers: list[str], rows: list[list[Any]]) -> bytes:
    """Serialize tabular data into UTF-8 CSV bytes."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([_stringify_cell(cell) for cell in row])
    return buffer.getvalue().encode("utf-8")


def export_excel_bytes(
    *,
    title: str,
    headers: list[str],
    rows: list[list[Any]],
    sheet_name: str = "Report",
) -> bytes:
    """Generate a formatted Excel (.xlsx) workbook in memory."""
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = sheet_name[:31]

    ws.append([title])
    ws["A1"].font = Font(bold=True, size=14, color="0F172A")
    ws.append([f"Generated at {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}"])
    ws.append([])
    ws.append(headers)

    header_row_idx = 4
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=header_row_idx, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for row in rows:
        ws.append(
            [cell if isinstance(cell, (int, float)) else _stringify_cell(cell) for cell in row]
        )

    ws.freeze_panes = f"A{header_row_idx + 1}"

    for col_idx, header in enumerate(headers, start=1):
        max_len = len(header)
        for row in rows:
            if col_idx - 1 < len(row):
                max_len = max(max_len, len(_stringify_cell(row[col_idx - 1])))
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 12), 48)

    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()


def export_pdf_bytes(
    *,
    title: str,
    subtitle: str,
    headers: list[str],
    rows: list[list[Any]],
) -> bytes:
    """Generate a landscape PDF report table powered by ReportLab."""
    output = io.BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=landscape(letter),
        leftMargin=28,
        rightMargin=28,
        topMargin=28,
        bottomMargin=28,
    )
    styles = getSampleStyleSheet()
    elements: list[Any] = [
        Paragraph(f"<b>AssetSphere — {title}</b>", styles["Title"]),
        Paragraph(subtitle, styles["Normal"]),
        Spacer(1, 12),
    ]

    table_data: list[list[str]] = [headers] + [
        [_stringify_cell(cell)[:64] for cell in row] for row in rows
    ]
    if len(table_data) == 1:
        table_data.append(["No records found" if idx == 0 else "" for idx in range(len(headers))])

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return output.getvalue()
