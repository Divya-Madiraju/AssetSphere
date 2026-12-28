"""Tests for PDF/Excel/CSV report exports, SVG QR/barcode labels, and global search."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.seed import DEMO_PASSWORD, seed_enterprise_data


def _admin_headers(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@apex.example.com", "password": DEMO_PASSWORD},
    )
    assert res.status_code == 200
    token = res.json()["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("report_type", ["assets", "depreciation", "maintenance", "procurement"])
def test_all_report_exports_across_formats(
    client: TestClient,
    db_session: Session,
    report_type: str,
) -> None:
    """Each reporting dataset renders valid PDF, XLSX, and CSV payloads."""
    seed_enterprise_data(db_session)
    headers = _admin_headers(client)

    pdf_res = client.get(f"/api/v1/reports/{report_type}?format=pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"].startswith("application/pdf")
    assert pdf_res.content.startswith(b"%PDF-")

    xlsx_res = client.get(f"/api/v1/reports/{report_type}?format=xlsx", headers=headers)
    assert xlsx_res.status_code == 200
    assert "spreadsheetml" in xlsx_res.headers["content-type"]
    assert xlsx_res.content.startswith(b"PK")

    csv_res = client.get(f"/api/v1/reports/{report_type}?format=csv", headers=headers)
    assert csv_res.status_code == 200
    assert csv_res.headers["content-type"].startswith("text/csv")
    assert len(csv_res.text.splitlines()) >= 1


def test_asset_qr_barcode_svg_and_global_search_scoping(
    client: TestClient,
    db_session: Session,
) -> None:
    """QR/Code128 SVG generators and tenant-scoped global search return valid results."""
    seed_enterprise_data(db_session)
    headers = _admin_headers(client)

    assets = client.get("/api/v1/assets", headers=headers).json()["items"]
    target = assets[0]

    qr = client.get(f"/api/v1/assets/{target['id']}/qr", headers=headers)
    assert qr.status_code == 200
    assert qr.headers["content-type"].startswith("image/svg+xml")
    assert "<svg" in qr.text

    barcode = client.get(f"/api/v1/assets/{target['id']}/barcode", headers=headers)
    assert barcode.status_code == 200
    assert barcode.headers["content-type"].startswith("image/svg+xml")
    assert "<svg" in barcode.text

    search_res = client.get("/api/v1/search?q=Apex&limit=20", headers=headers)
    assert search_res.status_code == 200
    hits = search_res.json()["results"]
    assert all("VBL-" not in h["title"] for h in hits)

    asset_search = client.get(f"/api/v1/search?q={target['asset_tag']}", headers=headers)
    assert asset_search.status_code == 200
    assert asset_search.json()["total"] >= 1
    assert asset_search.json()["results"][0]["route"] == f"/assets/{target['id']}"
