"""API integration tests for procurement workflows, analytics, global search, and exports."""

from fastapi.testclient import TestClient


def test_procurement_analytics_search_and_exports_api(client: TestClient) -> None:
    """Procurement, analytics, search, and PDF/XLSX/CSV reports work end-to-end."""
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Helios Labs",
            "organization_slug": "helios-labs",
            "full_name": "Helena Admin",
            "email": "helena@helios.example.com",
            "password": "StrongPassword!123",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    vendor = client.post(
        "/api/v1/procurement/vendors",
        headers=headers,
        json={"code": "THERMO", "name": "Thermo Fisher Scientific"},
    )
    assert vendor.status_code == 201
    vendor_id = vendor.json()["id"]

    budget = client.post(
        "/api/v1/procurement/budgets",
        headers=headers,
        json={"fiscal_year": 2026, "name": "Lab Equipment", "allocated_amount": "40000.00"},
    )
    assert budget.status_code == 201
    budget_id = budget.json()["id"]

    req = client.post(
        "/api/v1/procurement/requisitions",
        headers=headers,
        json={
            "title": "Centrifuge Purchase",
            "budget_id": budget_id,
            "items": [
                {"item_name": "Beckman Centrifuge", "quantity": 1, "unit_price": "8500.00"}
            ],
        },
    )
    assert req.status_code == 201
    req_id = req.json()["id"]

    submit_res = client.post(
        f"/api/v1/procurement/requisitions/{req_id}/submit",
        headers=headers,
    )
    assert submit_res.status_code == 200
    assert (
        client.post(
            f"/api/v1/procurement/requisitions/{req_id}/decide",
            headers=headers,
            json={"decision": "approve"},
        ).status_code
        == 200
    )

    po = client.post(
        "/api/v1/procurement/purchase-orders",
        headers=headers,
        json={
            "vendor_id": vendor_id,
            "requisition_id": req_id,
            "order_date": "2026-04-15",
        },
    )
    assert po.status_code == 201
    po_id = po.json()["id"]
    po_item_id = po.json()["items"][0]["id"]

    receipt = client.post(
        f"/api/v1/procurement/purchase-orders/{po_id}/receive",
        headers=headers,
        json={
            "commission_assets": True,
            "lines": [{"po_item_id": po_item_id, "quantity_received": 1}],
        },
    )
    assert receipt.status_code == 201
    assert receipt.json()["commissioned_assets_count"] == 1

    # Analytics & Search
    ana = client.get("/api/v1/analytics/overview", headers=headers)
    assert ana.status_code == 200
    assert ana.json()["total_asset_count"] == 1
    assert ana.json()["procurement"]["total_spent"] == "8500.00"

    srch = client.get("/api/v1/search?q=Centrifuge", headers=headers)
    assert srch.status_code == 200
    assert srch.json()["total"] >= 1

    # CSV, XLSX, and PDF exports
    assert client.get("/api/v1/reports/assets?format=csv", headers=headers).status_code == 200
    xlsx_res = client.get("/api/v1/reports/procurement?format=xlsx", headers=headers)
    assert xlsx_res.status_code == 200
    assert xlsx_res.content[:2] == b"PK"
    pdf_res = client.get("/api/v1/reports/assets?format=pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")
