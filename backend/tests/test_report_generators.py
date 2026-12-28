"""Unit tests verifying CSV, Excel (.xlsx), and PDF binary report outputs."""

import io

from openpyxl import load_workbook

from app.services.report_generators import (
    export_csv_bytes,
    export_excel_bytes,
    export_pdf_bytes,
)


def test_csv_excel_and_pdf_generators_produce_valid_binaries() -> None:
    """All three report exporters generate parseable valid outputs."""
    headers = ["Asset Tag", "Name", "Status", "Book Value"]
    rows = [
        ["AST-0001", "Server Rack A", "assigned", 12500.50],
        ["AST-0002", "CNC Lathe", "in_maintenance", 48000.00],
    ]

    csv_bytes = export_csv_bytes(headers, rows)
    csv_text = csv_bytes.decode("utf-8")
    assert "AST-0001,Server Rack A,assigned,12500.5" in csv_text

    xlsx_bytes = export_excel_bytes(
        title="Asset Valuation",
        headers=headers,
        rows=rows,
        sheet_name="Assets",
    )
    wb = load_workbook(io.BytesIO(xlsx_bytes))
    ws = wb["Assets"]
    assert ws.cell(row=1, column=1).value == "Asset Valuation"
    assert ws.cell(row=5, column=1).value == "AST-0001"

    pdf_bytes = export_pdf_bytes(
        title="Asset Valuation",
        subtitle="Generated for Tenant Org",
        headers=headers,
        rows=rows,
    )
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 500
