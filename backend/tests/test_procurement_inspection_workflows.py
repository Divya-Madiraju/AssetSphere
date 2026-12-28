"""Integration workflow tests for procurement partial receipts and inspection corrective actions."""

from datetime import date
from decimal import Decimal
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.seed import DEMO_PASSWORD, seed_enterprise_data


def _auth_header(client: TestClient, email: str) -> dict[str, str]:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": DEMO_PASSWORD})
    assert res.status_code == 200
    token = res.json()["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_procurement_partial_goods_receipt_and_asset_commissioning(
    client: TestClient,
    db_session: Session,
) -> None:
    """PO partial receipt marks status partially_received until final balance completes delivery."""
    seed_enterprise_data(db_session)
    proc_headers = _auth_header(client, "procurement@apex.example.com")
    fin_headers = _auth_header(client, "finance@apex.example.com")

    vendor = client.post(
        "/api/v1/procurement/vendors",
        headers=proc_headers,
        json={"code": "VND-TEST", "name": "Precision Robotics Inc"},
    ).json()
    budget = client.post(
        "/api/v1/procurement/budgets",
        headers=fin_headers,
        json={
            "fiscal_year": 2026,
            "name": "Test Automation CapEx",
            "allocated_amount": 10000.00,
            "currency": "USD",
        },
    ).json()

    # Rejection workflow check: submit -> finance reject
    req_rejected = client.post(
        "/api/v1/procurement/requisitions",
        headers=proc_headers,
        json={
            "title": "Overpriced Cluster",
            "budget_id": budget["id"],
            "items": [{"item_name": "GPU Node", "quantity": 1, "unit_price": 4000.00}],
        },
    ).json()
    client.post(
        f"/api/v1/procurement/requisitions/{req_rejected['id']}/submit",
        headers=proc_headers,
    )
    decided = client.post(
        f"/api/v1/procurement/requisitions/{req_rejected['id']}/decide",
        headers=fin_headers,
        json={"decision": "reject", "reason": "Defer to Q3"},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "rejected"

    # Issue PO for 2 units directly under budget
    po_res = client.post(
        "/api/v1/procurement/purchase-orders",
        headers=proc_headers,
        json={
            "vendor_id": vendor["id"],
            "budget_id": budget["id"],
            "order_date": str(date.today()),
            "items": [
                {"item_name": "Industrial Barcode Terminal", "quantity": 2, "unit_price": 1200}
            ],
        },
    )
    assert po_res.status_code == 201
    po = po_res.json()
    po_item_id = po["items"][0]["id"]

    # Partial receipt of 1 unit -> status partially_received, 1 asset commissioned
    rec1 = client.post(
        f"/api/v1/procurement/purchase-orders/{po['id']}/receive",
        headers=proc_headers,
        json={
            "commission_assets": True,
            "lines": [{"po_item_id": po_item_id, "quantity_received": 1}],
        },
    )
    assert rec1.status_code == 201
    assert rec1.json()["commissioned_assets_count"] == 1

    po_after_1 = next(
        row
        for row in client.get("/api/v1/procurement/purchase-orders", headers=proc_headers).json()[
            "items"
        ]
        if row["id"] == po["id"]
    )
    assert po_after_1["status"] == "partially_received"

    # Final receipt of remaining 1 unit -> status received
    rec2 = client.post(
        f"/api/v1/procurement/purchase-orders/{po['id']}/receive",
        headers=proc_headers,
        json={
            "commission_assets": True,
            "lines": [{"po_item_id": po_item_id, "quantity_received": 1}],
        },
    )
    assert rec2.status_code == 201

    budgets_after: list[dict[str, Any]] = client.get(
        "/api/v1/procurement/budgets", headers=proc_headers
    ).json()
    matched = next(b for b in budgets_after if b["id"] == budget["id"])
    assert Decimal(matched["spent_amount"]) == Decimal("2400.00")


def test_inspection_failure_triggers_corrective_action_and_work_order(
    client: TestClient,
    db_session: Session,
) -> None:
    """Failed checklist items open defect corrective actions and corrective maintenance."""
    seed_enterprise_data(db_session)
    insp_headers = _auth_header(client, "inspector@apex.example.com")
    admin_headers = _auth_header(client, "admin@apex.example.com")

    asset = client.get("/api/v1/assets", headers=admin_headers).json()["items"][0]

    tpl_res = client.post(
        "/api/v1/inspections/templates",
        headers=admin_headers,
        json={
            "name": "Safety Interlock Verification",
            "code": "SFT-ITL-01",
            "items": [
                {
                    "order_index": 1,
                    "prompt": "Guard interlock trips relay within 50ms",
                    "severity_if_failed": "critical",
                },
                {
                    "order_index": 2,
                    "prompt": "Warning placard readable",
                    "severity_if_failed": "low",
                },
            ],
        },
    )
    assert tpl_res.status_code == 201
    tpl = tpl_res.json()

    sched = client.post(
        "/api/v1/inspections",
        headers=insp_headers,
        json={
            "asset_id": asset["id"],
            "template_id": tpl["id"],
            "scheduled_date": str(date.today()),
        },
    )
    assert sched.status_code == 201
    insp = sched.json()

    exec_res = client.post(
        f"/api/v1/inspections/{insp['id']}/execute",
        headers=insp_headers,
        json={
            "create_work_order_on_failure": True,
            "notes": "Guard relay delayed",
            "results": [
                {
                    "template_item_id": tpl["items"][0]["id"],
                    "passed": False,
                    "notes": "Relay latency 140ms",
                },
                {
                    "template_item_id": tpl["items"][1]["id"],
                    "passed": True,
                },
            ],
        },
    )
    assert exec_res.status_code == 200
    body = exec_res.json()
    assert Decimal(body["score"]) == Decimal("50.00")
    assert body["outcome"] == "failed"

    actions = client.get("/api/v1/inspections/corrective-actions", headers=insp_headers).json()[
        "items"
    ]
    opened = next(a for a in actions if a["inspection_id"] == insp["id"])
    assert opened["work_order_id"] is not None

    verified = client.patch(
        f"/api/v1/inspections/corrective-actions/{opened['id']}",
        headers=insp_headers,
        json={"status": "verified"},
    )
    assert verified.status_code == 200
    assert verified.json()["status"] == "verified"
