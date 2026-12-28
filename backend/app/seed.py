"""Idempotent realistic multi-tenant enterprise demo seed CLI and helper."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.rbac import Role
from app.core.security import hash_password
from app.models import (
    Asset,
    AssetAssignment,
    AssetCategory,
    AssetLifecycleEvent,
    AuditLog,
    Department,
    Inspection,
    InspectionTemplate,
    InspectionTemplateItem,
    Location,
    MaintenanceSchedule,
    Notification,
    Organization,
    ProcurementBudget,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseRequisition,
    RequisitionItem,
    User,
    Vendor,
    VendorContract,
    Warranty,
    WorkOrder,
)
from app.models.finance import DepreciationEntry
from app.models.user import DashboardPreference
from app.services.depreciation_engine import compute_depreciation_schedule

DEMO_PASSWORD = "AssetSphere#2026"


def seed_enterprise_data(db: Session) -> dict[str, int]:
    """Seed two multi-tenant organizations with full enterprise operational records."""
    existing = db.scalars(
        select(Organization).where(Organization.slug == "apex-manufacturing")
    ).first()
    if existing is not None:
        return {"organizations_created": 0, "assets_created": 0}

    apex = Organization(
        name="Apex Global Manufacturing",
        slug="apex-manufacturing",
        domain="apex-mfg.example.com",
        currency="USD",
        timezone="America/Chicago",
        fiscal_year_start_month=1,
    )
    vanguard = Organization(
        name="Vanguard BioLabs",
        slug="vanguard-biolabs",
        domain="vanguard-bio.example.com",
        currency="EUR",
        timezone="Europe/Berlin",
        fiscal_year_start_month=4,
    )
    db.add_all([apex, vanguard])
    db.flush()

    pw_hash = hash_password(DEMO_PASSWORD)
    role_users_spec = [
        ("superadmin@assetsphere.example.com", "Aria Sterling", Role.SUPER_ADMIN, "Platform Admin"),
        ("admin@apex.example.com", "Marcus Vance", Role.ORG_ADMIN, "VP Infrastructure"),
        ("assets@apex.example.com", "Elena Rostova", Role.ASSET_MANAGER, "Head of Asset Ops"),
        ("finance@apex.example.com", "David Chen", Role.FINANCE_MANAGER, "Corporate Controller"),
        ("procurement@apex.example.com", "Priya Nair", Role.PROCUREMENT_OFFICER, "Lead Buyer"),
        ("tech@apex.example.com", "Lucas Morales", Role.MAINTENANCE_TECHNICIAN, "Lead Technician"),
        ("inspector@apex.example.com", "Hannah Brooks", Role.INSPECTOR, "Compliance Auditor"),
        ("viewer@apex.example.com", "Noah Bennett", Role.VIEWER, "Operations Analyst"),
    ]
    users: dict[str, User] = {}
    for email, name, role, title in role_users_spec:
        u = User(
            organization_id=apex.id,
            email=email,
            full_name=name,
            password_hash=pw_hash,
            role=role.value,
            job_title=title,
        )
        db.add(u)
        db.flush()
        db.add(
            DashboardPreference(
                organization_id=apex.id,
                user_id=u.id,
                layout_config={
                    "widgets": [
                        "kpi_summary",
                        "asset_status_distribution",
                        "depreciation_trend",
                        "maintenance_expenditure",
                        "warranty_expirations",
                        "procurement_spend",
                    ]
                },
                default_theme="light",
            )
        )
        users[role.value] = u

    vanguard_admin = User(
        organization_id=vanguard.id,
        email="admin@vanguard-bio.example.com",
        full_name="Clara Weber",
        password_hash=pw_hash,
        role=Role.ORG_ADMIN.value,
        job_title="Lab Operations Director",
    )
    db.add(vanguard_admin)

    # Structure
    depts = {
        "ENG": Department(
            organization_id=apex.id,
            name="Precision Engineering",
            code="ENG",
            cost_center="CC-100",
            manager_user_id=users["asset_manager"].id,
        ),
        "MFG": Department(
            organization_id=apex.id,
            name="Automated Assembly",
            code="MFG",
            cost_center="CC-200",
        ),
        "IT": Department(
            organization_id=apex.id,
            name="Enterprise IT",
            code="IT",
            cost_center="CC-300",
        ),
        "LOG": Department(
            organization_id=apex.id,
            name="Warehouse & Logistics",
            code="LOG",
            cost_center="CC-400",
        ),
    }
    locs = {
        "CHI": Location(
            organization_id=apex.id,
            name="Chicago MegaPlant",
            code="CHI-PLT1",
            city="Chicago",
            country="USA",
            building="Building A",
        ),
        "AUS": Location(
            organization_id=apex.id,
            name="Austin R&D Campus",
            code="AUS-RND",
            city="Austin",
            country="USA",
            building="Lab West",
        ),
        "DET": Location(
            organization_id=apex.id,
            name="Detroit Distribution Hub",
            code="DET-HUB",
            city="Detroit",
            country="USA",
            building="Bay 4",
        ),
    }
    cats = {
        "CNC": AssetCategory(
            organization_id=apex.id,
            name="CNC & Robotics",
            code="CNC",
            default_depreciation_method="straight_line",
            default_useful_life_months=84,
            default_salvage_percent=Decimal("10.00"),
        ),
        "IT": AssetCategory(
            organization_id=apex.id,
            name="Servers & Workstations",
            code="IT-HW",
            default_depreciation_method="declining_balance",
            default_useful_life_months=36,
            default_salvage_percent=Decimal("10.00"),
        ),
        "FLT": AssetCategory(
            organization_id=apex.id,
            name="Material Handling Fleet",
            code="FLEET",
            default_depreciation_method="straight_line",
            default_useful_life_months=60,
            default_salvage_percent=Decimal("15.00"),
        ),
    }
    db.add_all([*depts.values(), *locs.values(), *cats.values()])
    db.flush()

    vendors = [
        Vendor(
            organization_id=apex.id,
            code="HAAS",
            name="Haas Automation Inc.",
            contact_name="Greg Miller",
            email="sales@haas.example.com",
            payment_terms="Net 30",
            rating=Decimal("4.80"),
        ),
        Vendor(
            organization_id=apex.id,
            code="DELL",
            name="Dell Technologies Enterprise",
            contact_name="Sarah Kim",
            email="enterprise@dell.example.com",
            payment_terms="Net 45",
            rating=Decimal("4.60"),
        ),
        Vendor(
            organization_id=apex.id,
            code="TOYOTA-MH",
            name="Toyota Material Handling",
            contact_name="Carlos Diaz",
            email="fleet@tmh.example.com",
            payment_terms="Net 30",
            rating=Decimal("4.90"),
        ),
    ]
    db.add_all(vendors)
    db.flush()

    today = date.today()
    asset_specs = [
        (
            "AST-2026-0001", "Haas UMC-750 5-Axis CNC", "CNC", "MFG", "CHI",
            "assigned", "excellent", Decimal("145000.00"), "Haas", "UMC-750",
        ),
        (
            "AST-2026-0002", "FANUC M-20iD Robotic Arm", "CNC", "MFG", "CHI",
            "assigned", "good", Decimal("68000.00"), "FANUC", "M-20iD",
        ),
        (
            "AST-2026-0003", "Dell PowerEdge R760 Cluster", "IT", "IT", "AUS",
            "assigned", "excellent", Decimal("24000.00"), "Dell", "R760",
        ),
        (
            "AST-2026-0004", "Toyota 8FBCU25 Electric Forklift", "FLT", "LOG", "DET",
            "in_maintenance", "fair", Decimal("38000.00"), "Toyota", "8FBCU25",
        ),
        (
            "AST-2026-0005", "ThinkPad P16 Mobile Workstation", "IT", "ENG", "AUS",
            "assigned", "excellent", Decimal("3800.00"), "Lenovo", "P16 Gen2",
        ),
        (
            "AST-2026-0006", "Keyence IM-8000 Optical Comparator", "CNC", "ENG", "CHI",
            "in_stock", "excellent", Decimal("52000.00"), "Keyence", "IM-8000",
        ),
        (
            "AST-2026-0007", "Crown SP3500 Stockpicker", "FLT", "LOG", "DET",
            "assigned", "good", Decimal("29500.00"), "Crown", "SP3500",
        ),
        (
            "AST-2026-0008", "Cisco Catalyst 9500 Core Switch", "IT", "IT", "CHI",
            "assigned", "excellent", Decimal("16500.00"), "Cisco", "C9500",
        ),
        (
            "AST-2026-0009", "Zeiss Contura CMM Metrology", "CNC", "ENG", "CHI",
            "in_inspection", "good", Decimal("112000.00"), "Zeiss", "Contura",
        ),
        (
            "AST-2026-0010", "MacBook Pro 16 M4 Max", "IT", "ENG", "AUS",
            "in_stock", "excellent", Decimal("4200.00"), "Apple", "MBP-16",
        ),
    ]
    created_assets: list[Asset] = []
    for idx, (tag, name, cat_k, dept_k, loc_k, st, cond, cost, mfg, mdl) in enumerate(asset_specs):
        cat_obj = cats[cat_k]
        salvage = (cost * cat_obj.default_salvage_percent / Decimal("100")).quantize(
            Decimal("0.01")
        )
        in_service = today - timedelta(days=120 + idx * 15)
        schedule = compute_depreciation_schedule(
            acquisition_cost=cost,
            salvage_value=salvage,
            useful_life_months=cat_obj.default_useful_life_months,
            method=cat_obj.default_depreciation_method,
            start_date=in_service,
        )
        posted_pts = [pt for pt in schedule if pt.period_date <= today][:3]
        accum = posted_pts[-1].accumulated_depreciation if posted_pts else Decimal("0.00")
        book_val = posted_pts[-1].closing_book_value if posted_pts else cost

        asset = Asset(
            organization_id=apex.id,
            asset_tag=tag,
            serial_number=f"SN-{tag[-4:]}-{idx + 101}",
            name=name,
            category_id=cat_obj.id,
            department_id=depts[dept_k].id,
            location_id=locs[loc_k].id,
            custodian_user_id=users["asset_manager"].id if st == "assigned" else None,
            status=st,
            condition=cond,
            manufacturer=mfg,
            model_name=mdl,
            purchase_date=in_service - timedelta(days=7),
            in_service_date=in_service,
            purchase_cost=cost,
            salvage_value=salvage,
            useful_life_months=cat_obj.default_useful_life_months,
            depreciation_method=cat_obj.default_depreciation_method,
            accumulated_depreciation=accum,
            current_book_value=book_val,
            vendor_id=vendors[idx % len(vendors)].id,
            qr_payload=f"assetsphere://asset/{tag}",
            barcode_value=tag,
        )
        db.add(asset)
        db.flush()
        created_assets.append(asset)

        for pt in posted_pts:
            db.add(
                DepreciationEntry(
                    organization_id=apex.id,
                    asset_id=asset.id,
                    period_date=pt.period_date,
                    period_index=pt.period_index,
                    method=asset.depreciation_method,
                    opening_book_value=pt.opening_book_value,
                    depreciation_expense=pt.depreciation_expense,
                    accumulated_depreciation=pt.accumulated_depreciation,
                    closing_book_value=pt.closing_book_value,
                    posted_by_id=users["finance_manager"].id,
                )
            )

        db.add(
            AssetLifecycleEvent(
                organization_id=apex.id,
                asset_id=asset.id,
                actor_user_id=users["asset_manager"].id,
                event_type="commissioned",
                title=f"Commissioned {tag}",
                description=f"Placed into service at {locs[loc_k].name}",
            )
        )
        if st == "assigned":
            db.add(
                AssetAssignment(
                    organization_id=apex.id,
                    asset_id=asset.id,
                    user_id=users["asset_manager"].id,
                    checked_out_by_id=users["org_admin"].id,
                    checkout_condition=cond,
                )
            )

    # Maintenance Schedules & Work Orders
    db.add(
        MaintenanceSchedule(
            organization_id=apex.id,
            asset_id=created_assets[0].id,
            title="Spindle Lubrication & Calibration",
            maintenance_type="preventive",
            interval_days=60,
            next_due_date=today + timedelta(days=5),
            assigned_technician_id=users["maintenance_technician"].id,
            estimated_cost=Decimal("450.00"),
        )
    )
    db.add_all(
        [
            WorkOrder(
                organization_id=apex.id,
                work_order_number="WO-2026-0001",
                asset_id=created_assets[3].id,
                title="Replace Forklift Drive Contactor",
                maintenance_type="corrective",
                priority="high",
                status="in_progress",
                assigned_technician_id=users["maintenance_technician"].id,
                requested_by_id=users["asset_manager"].id,
                scheduled_date=today,
                due_date=today + timedelta(days=2),
            ),
            WorkOrder(
                organization_id=apex.id,
                work_order_number="WO-2026-0002",
                asset_id=created_assets[0].id,
                title="Coolant Pump Seal Service",
                maintenance_type="preventive",
                priority="medium",
                status="completed",
                assigned_technician_id=users["maintenance_technician"].id,
                scheduled_date=today - timedelta(days=14),
                downtime_hours=Decimal("4.50"),
                labor_cost=Decimal("360.00"),
                parts_cost=Decimal("215.00"),
                total_cost=Decimal("575.00"),
                resolution_notes="Replaced mechanical seal and pressure tested",
            ),
        ]
    )

    # Procurement Budgets, Requisition, PO
    budget = ProcurementBudget(
        organization_id=apex.id,
        fiscal_year=today.year,
        department_id=depts["MFG"].id,
        name="Manufacturing Capital Equipment",
        allocated_amount=Decimal("250000.00"),
        committed_amount=Decimal("18500.00"),
        spent_amount=Decimal("64000.00"),
    )
    db.add(budget)
    db.flush()

    req = PurchaseRequisition(
        organization_id=apex.id,
        req_number="PR-2026-0001",
        title="Automated Barcode Scanners & Edge Gateways",
        department_id=depts["LOG"].id,
        budget_id=budget.id,
        requester_id=users["procurement_officer"].id,
        status="submitted",
        priority="high",
        needed_by_date=today + timedelta(days=14),
        total_estimated_amount=Decimal("12400.00"),
        justification="Expand bay scanning throughput for Q2 volume",
    )
    db.add(req)
    db.flush()
    db.add(
        RequisitionItem(
            organization_id=apex.id,
            requisition_id=req.id,
            category_id=cats["IT"].id,
            item_name="Zebra Ultra-Rugged Scanner Kit",
            quantity=8,
            unit_price=Decimal("1550.00"),
            line_total=Decimal("12400.00"),
        )
    )

    po = PurchaseOrder(
        organization_id=apex.id,
        po_number="PO-2026-0001",
        vendor_id=vendors[0].id,
        budget_id=budget.id,
        status="issued",
        order_date=today - timedelta(days=5),
        expected_delivery_date=today + timedelta(days=10),
        total_amount=Decimal("18500.00"),
        created_by_id=users["procurement_officer"].id,
    )
    db.add(po)
    db.flush()
    db.add(
        PurchaseOrderItem(
            organization_id=apex.id,
            purchase_order_id=po.id,
            category_id=cats["CNC"].id,
            item_name="Haas Rotary Indexer HRT210",
            quantity_ordered=1,
            quantity_received=0,
            unit_price=Decimal("18500.00"),
            line_total=Decimal("18500.00"),
        )
    )

    # Warranties, Contracts, Inspections, Notifications, Audit
    db.add(
        Warranty(
            organization_id=apex.id,
            asset_id=created_assets[0].id,
            vendor_id=vendors[0].id,
            provider_name="Haas Factory Platinum",
            warranty_type="extended",
            policy_number="HAAS-PLT-9012",
            start_date=today - timedelta(days=340),
            end_date=today + timedelta(days=25),
            status="expiring_soon",
        )
    )
    db.add(
        VendorContract(
            organization_id=apex.id,
            contract_number="CNT-2026-0001",
            vendor_id=vendors[1].id,
            title="Dell 4-Hour ProSupport SLA",
            contract_type="sla",
            start_date=today - timedelta(days=180),
            end_date=today + timedelta(days=185),
            annual_value=Decimal("14200.00"),
            auto_renew=True,
            status="active",
        )
    )

    tpl = InspectionTemplate(
        organization_id=apex.id,
        name="CNC & Heavy Machinery Safety Checklist",
        code="CNC-SAFE",
        category_id=cats["CNC"].id,
    )
    db.add(tpl)
    db.flush()
    db.add_all(
        [
            InspectionTemplateItem(
                organization_id=apex.id,
                template_id=tpl.id,
                order_index=1,
                prompt="Emergency stop & safety interlocks responsive",
                severity_if_failed="critical",
            ),
            InspectionTemplateItem(
                organization_id=apex.id,
                template_id=tpl.id,
                order_index=2,
                prompt="Hydraulic lines and guards free of leaks/damage",
                severity_if_failed="high",
            ),
        ]
    )
    db.add(
        Inspection(
            organization_id=apex.id,
            inspection_number="INS-2026-0001",
            asset_id=created_assets[8].id,
            template_id=tpl.id,
            inspector_id=users["inspector"].id,
            scheduled_date=today,
            due_date=today + timedelta(days=3),
            status="scheduled",
        )
    )

    db.add_all(
        [
            Notification(
                organization_id=apex.id,
                category="warranty",
                severity="warning",
                title="Warranty Expiring in 25 Days",
                message="Haas UMC-750 (AST-2026-0001) extended warranty expires soon.",
                entity_type="asset",
                entity_id=str(created_assets[0].id),
            ),
            Notification(
                organization_id=apex.id,
                category="procurement",
                severity="info",
                title="Requisition PR-2026-0001 Pending Approval",
                message="Automated Barcode Scanners ($12,400) awaiting Finance approval.",
                entity_type="purchase_requisition",
                entity_id=str(req.id),
            ),
        ]
    )
    db.add(
        AuditLog(
            organization_id=apex.id,
            actor_user_id=users["org_admin"].id,
            actor_email=users["org_admin"].email,
            action="organization.seeded",
            entity_type="organization",
            entity_id=str(apex.id),
            summary="Initialized Apex Global Manufacturing enterprise asset portfolio",
        )
    )

    # Seed 2nd tenant asset for multi-tenant isolation visibility
    db.add(
        Asset(
            organization_id=vanguard.id,
            asset_tag="VBL-2026-0001",
            name="Thermo CryoFreezer -80C",
            status="assigned",
            condition="excellent",
            purchase_cost=Decimal("19500.00"),
            current_book_value=Decimal("19500.00"),
            qr_payload="assetsphere://asset/VBL-2026-0001",
            barcode_value="VBL-2026-0001",
        )
    )

    db.commit()
    return {"organizations_created": 2, "assets_created": len(created_assets) + 1}


def main() -> None:
    """CLI entrypoint for seeding demo enterprise data."""
    with SessionLocal() as db:
        result = seed_enterprise_data(db)
        print(f"Seed complete: {result}")


if __name__ == "__main__":
    main()
