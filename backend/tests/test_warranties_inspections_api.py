"""API integration tests for warranties, vendor contracts, claims, and digital inspections."""

from datetime import date, timedelta

from fastapi.testclient import TestClient


def test_warranties_contracts_and_inspections_api(client: TestClient) -> None:
    """Warranties, contract renewals, claims, checklist execution, and compliance work via API."""
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Titan Energy",
            "organization_slug": "titan-energy",
            "full_name": "Tessa Admin",
            "email": "tessa@titan.example.com",
            "password": "StrongPassword!123",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    asset = client.post(
        "/api/v1/assets",
        headers=headers,
        json={"name": "Solar Inverter 50kW", "purchase_cost": "14000.00"},
    ).json()
    vendor = client.post(
        "/api/v1/procurement/vendors",
        headers=headers,
        json={"code": "SMA", "name": "SMA Solar Tech"},
    ).json()

    soon = (date.today() + timedelta(days=20)).isoformat()
    war = client.post(
        "/api/v1/warranties",
        headers=headers,
        json={
            "asset_id": asset["id"],
            "vendor_id": vendor["id"],
            "provider_name": "SMA Extended Care",
            "start_date": date.today().isoformat(),
            "end_date": soon,
        },
    )
    assert war.status_code == 201

    contract = client.post(
        "/api/v1/warranties/contracts",
        headers=headers,
        json={
            "vendor_id": vendor["id"],
            "title": "Annual Inverter Service",
            "start_date": date.today().isoformat(),
            "end_date": soon,
            "annual_value": "2400.00",
        },
    )
    assert contract.status_code == 201

    sweep = client.post("/api/v1/warranties/alerts/sweep?horizon_days=45", headers=headers)
    assert sweep.status_code == 200
    assert sweep.json()["count"] == 2

    renew = client.post(
        f"/api/v1/warranties/contracts/{contract.json()['id']}/renew",
        headers=headers,
        json={
            "new_start_date": soon,
            "new_end_date": (date.today() + timedelta(days=385)).isoformat(),
        },
    )
    assert renew.status_code == 200
    assert renew.json()["status"] == "active"

    tpl = client.post(
        "/api/v1/inspections/templates",
        headers=headers,
        json={
            "name": "Inverter Thermal Check",
            "code": "INV-THM",
            "items": [
                {
                    "order_index": 1,
                    "prompt": "DC disconnect operational",
                    "severity_if_failed": "high",
                }
            ],
        },
    )
    assert tpl.status_code == 201
    item_id = tpl.json()["items"][0]["id"]

    insp = client.post(
        "/api/v1/inspections",
        headers=headers,
        json={
            "asset_id": asset["id"],
            "template_id": tpl.json()["id"],
            "scheduled_date": date.today().isoformat(),
        },
    )
    assert insp.status_code == 201

    exec_res = client.post(
        f"/api/v1/inspections/{insp.json()['id']}/execute",
        headers=headers,
        json={
            "create_work_order_on_failure": True,
            "results": [{"template_item_id": item_id, "passed": False, "notes": "Overheating"}],
        },
    )
    assert exec_res.status_code == 200
    assert exec_res.json()["outcome"] == "failed"

    comp = client.get("/api/v1/inspections/compliance", headers=headers)
    assert comp.status_code == 200
    assert comp.json()["failed_count"] == 1
    assert comp.json()["open_corrective_actions"] == 1
