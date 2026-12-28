"""End-to-end backend cradle-to-grave asset lifecycle integration test."""

from datetime import date, timedelta

from fastapi.testclient import TestClient


def test_cradle_to_grave_enterprise_asset_lifecycle(client: TestClient) -> None:
    """Verify full cradle-to-grave asset lifecycle across all modules."""
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Quantum Dynamics",
            "organization_slug": "quantum-dyn",
            "full_name": "Quinn Admin",
            "email": "quinn@quantum.example.com",
            "password": "StrongPassword!123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["tokens"]["access_token"]
    user_id = reg.json()["user"]["id"]
    h = {"Authorization": f"Bearer {token}"}

    cat = client.post(
        "/api/v1/categories",
        headers=h,
        json={
            "name": "Lab Spectrometers",
            "code": "SPEC",
            "default_depreciation_method": "straight_line",
            "default_useful_life_months": 24,
            "default_salvage_percent": "10.00",
        },
    ).json()
    loc1 = client.post(
        "/api/v1/locations",
        headers=h,
        json={"name": "Receiving Dock", "code": "RCV-1"},
    ).json()
    loc2 = client.post(
        "/api/v1/locations",
        headers=h,
        json={"name": "Analytical Lab", "code": "LAB-A"},
    ).json()
    dept = client.post(
        "/api/v1/departments",
        headers=h,
        json={"name": "Quality Control", "code": "QC"},
    ).json()

    vendor = client.post(
        "/api/v1/procurement/vendors",
        headers=h,
        json={"code": "AGILENT", "name": "Agilent Technologies"},
    ).json()
    budget = client.post(
        "/api/v1/procurement/budgets",
        headers=h,
        json={"fiscal_year": date.today().year, "name": "QC CapEx", "allocated_amount": "50000"},
    ).json()

    req = client.post(
        "/api/v1/procurement/requisitions",
        headers=h,
        json={
            "title": "Mass Spectrometer Acquisition",
            "department_id": dept["id"],
            "budget_id": budget["id"],
            "items": [
                {
                    "category_id": cat["id"],
                    "item_name": "Agilent 6495 LC/TQ",
                    "quantity": 1,
                    "unit_price": "24000.00",
                }
            ],
        },
    ).json()
    client.post(f"/api/v1/procurement/requisitions/{req['id']}/submit", headers=h)
    client.post(
        f"/api/v1/procurement/requisitions/{req['id']}/decide",
        headers=h,
        json={"decision": "approve"},
    )
    po = client.post(
        "/api/v1/procurement/purchase-orders",
        headers=h,
        json={
            "vendor_id": vendor["id"],
            "requisition_id": req["id"],
            "order_date": date.today().isoformat(),
        },
    ).json()
    client.post(
        f"/api/v1/procurement/purchase-orders/{po['id']}/receive",
        headers=h,
        json={
            "location_id": loc1["id"],
            "department_id": dept["id"],
            "commission_assets": True,
            "lines": [{"po_item_id": po["items"][0]["id"], "quantity_received": 1}],
        },
    )

    assets = client.get("/api/v1/assets", headers=h).json()["items"]
    assert len(assets) == 1
    asset_id = assets[0]["id"]

    # Checkout & relocate
    client.post(
        f"/api/v1/assets/{asset_id}/checkout",
        headers=h,
        json={"user_id": user_id, "checkout_condition": "excellent"},
    )
    client.post(
        f"/api/v1/assets/{asset_id}/transfer",
        headers=h,
        json={"to_location_id": loc2["id"], "reason": "Install on Lab A bench"},
    )

    # Maintenance work order
    wo = client.post(
        "/api/v1/maintenance/work-orders",
        headers=h,
        json={
            "asset_id": asset_id,
            "title": "Vacuum Turbo Calibration",
            "maintenance_type": "preventive",
            "scheduled_date": date.today().isoformat(),
        },
    ).json()
    client.post(
        f"/api/v1/maintenance/work-orders/{wo['id']}/complete",
        headers=h,
        json={
            "downtime_hours": "1.50",
            "labor_cost": "200.00",
            "parts_cost": "100.00",
            "resolution_notes": "Calibrated vacuum pressure",
        },
    )

    # Run depreciation & dispose
    dep_date = (date.today() + timedelta(days=35)).isoformat()
    dep_res = client.post(
        "/api/v1/finance/depreciation-runs",
        headers=h,
        json={"through_date": dep_date},
    )
    assert dep_res.status_code == 200
    assert dep_res.json()["entries_posted"] >= 1

    disp = client.post(
        f"/api/v1/finance/assets/{asset_id}/dispose",
        headers=h,
        json={
            "disposal_method": "sale",
            "disposal_date": dep_date,
            "proceeds": "23000.00",
            "notes": "Upgraded unit sold to partner lab",
        },
    )
    assert disp.status_code == 201

    # Verify full lifecycle timeline & analytics
    tl = client.get(f"/api/v1/assets/{asset_id}/timeline", headers=h).json()
    event_types = {e["event_type"] for e in tl["events"]}
    assert {
        "commissioned",
        "checked_out",
        "transferred",
        "maintenance_opened",
        "maintenance_completed",
        "disposed",
    }.issubset(event_types)

    analytics = client.get("/api/v1/analytics/overview", headers=h).json()
    assert analytics["total_maintenance_cost"] == "300.00"
    assert analytics["procurement"]["total_spent"] == "24000.00"
