"""API integration tests for maintenance and finance/depreciation endpoints."""

from fastapi.testclient import TestClient


def test_maintenance_and_finance_http_workflows(client: TestClient) -> None:
    """Schedules, work orders, depreciation runs, and asset disposal work end-to-end."""
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Indus Robotics",
            "organization_slug": "indus-robotics",
            "full_name": "Avery Admin",
            "email": "avery@indus.example.com",
            "password": "StrongPassword!123",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    asset = client.post(
        "/api/v1/assets",
        headers=headers,
        json={
            "name": "Laser Cutter XL",
            "in_service_date": "2026-01-01",
            "purchase_cost": "10000.00",
            "salvage_value": "1000.00",
            "useful_life_months": 18,
            "depreciation_method": "straight_line",
        },
    )
    assert asset.status_code == 201
    asset_id = asset.json()["id"]

    # Schedule & work order
    sched = client.post(
        "/api/v1/maintenance/schedules",
        headers=headers,
        json={
            "asset_id": asset_id,
            "title": "Optics Alignment",
            "interval_days": 30,
            "next_due_date": "2026-02-01",
        },
    )
    assert sched.status_code == 201

    auto_res = client.post(
        "/api/v1/maintenance/schedules/run-automation?horizon_days=7",
        headers=headers,
    )
    assert auto_res.status_code == 200
    assert auto_res.json()["created_work_orders"] == 1

    wo_list = client.get("/api/v1/maintenance/work-orders", headers=headers).json()["items"]
    wo_id = wo_list[0]["id"]
    comp = client.post(
        f"/api/v1/maintenance/work-orders/{wo_id}/complete",
        headers=headers,
        json={
            "downtime_hours": "2.00",
            "labor_cost": "150.00",
            "parts_cost": "50.00",
            "resolution_notes": "Aligned mirrors and tested cut depth",
        },
    )
    assert comp.status_code == 200
    assert comp.json()["total_cost"] == "200.00"

    # Depreciation run & disposal
    dep_run = client.post(
        "/api/v1/finance/depreciation-runs",
        headers=headers,
        json={"through_date": "2026-02-15"},
    )
    assert dep_run.status_code == 200
    assert dep_run.json()["entries_posted"] == 2

    sched_res = client.get(f"/api/v1/finance/assets/{asset_id}/schedule", headers=headers)
    assert sched_res.status_code == 200
    assert sched_res.json()[0]["is_posted"] is True

    disp_res = client.post(
        f"/api/v1/finance/assets/{asset_id}/dispose",
        headers=headers,
        json={
            "disposal_method": "sale",
            "disposal_date": "2026-03-01",
            "proceeds": "9500.00",
        },
    )
    assert disp_res.status_code == 201
    assert disp_res.json()["gain_or_loss"] == "500.00"

    fin_sum = client.get("/api/v1/finance/summary", headers=headers)
    assert fin_sum.status_code == 200
    assert fin_sum.json()["disposed_asset_count"] == 1
