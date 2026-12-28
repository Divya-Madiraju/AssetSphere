"""API integration tests for assets, QR/barcode SVG, bulk CSV, files, and audit logs."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings


def test_assets_workflows_codes_files_and_audit_api(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: object,
) -> None:
    """Full Asset API flow including SVG labels, workflows, CSV bulk, files, and isolation."""
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))  # type: ignore[attr-defined]

    reg_a = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Alpha Systems",
            "organization_slug": "alpha-sys",
            "full_name": "Alice Admin",
            "email": "alice@alpha.example.com",
            "password": "StrongPassword!123",
        },
    )
    assert reg_a.status_code == 201
    token_a = reg_a.json()["tokens"]["access_token"]
    user_a_id = reg_a.json()["user"]["id"]
    h_a = {"Authorization": f"Bearer {token_a}"}

    reg_b = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Beta Corp",
            "organization_slug": "beta-corp",
            "full_name": "Bob Admin",
            "email": "bob@beta.example.com",
            "password": "StrongPassword!123",
        },
    )
    token_b = reg_b.json()["tokens"]["access_token"]
    h_b = {"Authorization": f"Bearer {token_b}"}

    # Register asset
    create_res = client.post(
        "/api/v1/assets",
        headers=h_a,
        json={"name": "Precision Microscope", "purchase_cost": "6500.00"},
    )
    assert create_res.status_code == 201
    asset_id = create_res.json()["id"]

    # QR & Barcode SVGs
    qr_res = client.get(f"/api/v1/assets/{asset_id}/qr", headers=h_a)
    assert qr_res.status_code == 200
    assert "image/svg+xml" in qr_res.headers["content-type"]
    assert "<svg" in qr_res.text

    bc_res = client.get(f"/api/v1/assets/{asset_id}/barcode", headers=h_a)
    assert bc_res.status_code == 200
    assert "<svg" in bc_res.text

    # Cross-tenant isolation returns 404
    assert client.get(f"/api/v1/assets/{asset_id}", headers=h_b).status_code == 404

    # Checkout, checkin, timeline
    co_res = client.post(
        f"/api/v1/assets/{asset_id}/checkout",
        headers=h_a,
        json={"user_id": user_a_id, "checkout_condition": "excellent"},
    )
    assert co_res.status_code == 200
    ci_res = client.post(
        f"/api/v1/assets/{asset_id}/checkin",
        headers=h_a,
        json={"checkin_condition": "good"},
    )
    assert ci_res.status_code == 200
    tl_res = client.get(f"/api/v1/assets/{asset_id}/timeline", headers=h_a)
    assert tl_res.status_code == 200
    assert len(tl_res.json()["events"]) == 3

    # Bulk CSV import & export
    csv_bytes = b"name,purchase_cost\nLab Oscilloscope,1800.00\n"
    csv_res = client.post(
        "/api/v1/assets/import/csv",
        headers=h_a,
        files={"file": ("assets.csv", csv_bytes, "text/csv")},
    )
    assert csv_res.status_code == 200
    assert csv_res.json()["created_count"] == 1
    export_res = client.get("/api/v1/assets/export/csv", headers=h_a)
    assert export_res.status_code == 200
    assert "Lab Oscilloscope" in export_res.text

    # File upload & download + cross-tenant block
    up_res = client.post(
        "/api/v1/files",
        headers=h_a,
        data={"entity_type": "asset", "entity_id": asset_id, "category": "invoice"},
        files={"file": ("invoice.pdf", b"%PDF-1.4 sample", "application/pdf")},
    )
    assert up_res.status_code == 201
    att_id = up_res.json()["id"]
    dl_res = client.get(f"/api/v1/files/{att_id}/download", headers=h_a)
    assert dl_res.status_code == 200
    assert dl_res.content == b"%PDF-1.4 sample"
    assert client.get(f"/api/v1/files/{att_id}/download", headers=h_b).status_code == 404

    # Audit logs populated
    audit_res = client.get("/api/v1/audit-logs", headers=h_a)
    assert audit_res.status_code == 200
    assert audit_res.json()["total"] >= 4
