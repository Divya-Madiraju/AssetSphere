# AssetSphere

**Enterprise Asset Management (EAM) & Financial Lifecycle SaaS Platform**

AssetSphere is a multi-tenant, role-secured enterprise platform for managing organizational assets end-to-end across procurement, commissioning, custody workflows, preventive and corrective maintenance, depreciation accounting, vendor warranties, digital safety inspections, executive analytics, and compliance audit trails.

---

## Architecture Overview

| Layer | Technologies |
| --- | --- |
| **Backend API** | Python 3.12+, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2 |
| **Database** | PostgreSQL 16 (production & CI) |
| **Frontend UI** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons |
| **Security & Auth** | Argon2id password hashing, HS256 JWT access tokens + rotating refresh token families with reuse revocation, 8-role RBAC + granular permissions, strict tenant scoping, hardened HTTP response headers |
| **Exports & Labels** | ReportLab PDF reports & QR/Code128 SVG generators, OpenPyXL `.xlsx` workbooks, CSV bulk import/export |
| **Testing & CI** | Pytest, Vitest + React Testing Library, Playwright E2E, Ruff, Mypy, ESLint, GitHub Actions |
| **Infrastructure** | Multi-stage Dockerfiles (`backend/Dockerfile`, `frontend/Dockerfile` with Nginx API proxy) & `docker-compose.yml` |

---

## Functional Modules

1. **Asset Management & Lifecycle (`A` & `G`)**
   - Unique tenant-scoped asset tags (`uq_assets_org_asset_tag`), QR & Code128 SVG labels (`/assets/{id}/qr`, `/assets/{id}/barcode`), bulk CSV import & export, custody check-out / check-in, inter-location/department transfers, retirement, and immutable lifecycle timelines.
2. **Maintenance Management (`B`)**
   - Preventive maintenance schedules, PM due-date reminder automation (`/maintenance/schedules/run-automation`), work order queue, interactive monthly Maintenance Calendar, technician service logs, repair labor/parts costing, and downtime telemetry.
3. **Procurement Management (`C`)**
   - Multi-line purchase requisitions, submission & finance approval workflows, vendor registry, fiscal CapEx budgets (`allocated`, `committed`, `spent`, `remaining`), purchase orders, goods receipts with automatic asset commissioning, and invoice/quote attachments.
4. **Depreciation & Financial Management (`D`)**
   - Straight-line and declining-balance (with straight-line floor switch) monthly schedules, batch depreciation ledger postings, net book value tracking, and live asset disposal gain/loss preview and accounting execution.
5. **Warranty & Contract Management (`E`)**
   - Manufacturer/extended warranties, vendor SLA contracts, renewal workflows, warranty claim filing/adjudication/cost recovery, and automated expiration alert sweeps.
6. **Digital Inspection Management (`F`)**
   - Customizable pass/fail checklist templates, scheduled asset inspections, compliance scoring, automatic corrective action creation, and optional auto-generation of maintenance work orders on failed checks.
7. **Analytics, Reporting, Governance & Multi-Tenancy (`H`)**
   - Executive KPI overview, Recharts trend & breakdown visualizations, customizable per-user dashboard widget layout, multi-format PDF/XLSX/CSV reporting, cross-entity global search (`Ctrl+K`), notification center, immutable audit trail, dark/light themes, and Super Admin cross-tenant switcher.

---

## Quick Start with Docker Compose

```bash
docker compose up --build
```

- **Frontend UI (Nginx + SPA):** `http://localhost:8080`
- **Backend OpenAPI Docs:** `http://localhost:8000/docs`
- **PostgreSQL 16:** `localhost:5432`

On container startup, `backend/entrypoint.sh` automatically applies all Alembic migrations (`alembic upgrade head`) and seeds realistic multi-tenant sample data (`python -m app.seed`) when `SEED_DEMO_DATA=true`.

---

## Local Development Setup

### Backend

```bash
cd backend
python -m pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

Run backend verification:

```bash
cd backend
ruff check app tests
mypy app
pytest -v
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Run frontend verification:

```bash
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
```

---

## Seeded Demo Tenant & RBAC Accounts

All demo users share the password **`AssetSphere#2026`** (available via quick-fill role selector on the Sign In page):

| Role | Email | Key Capabilities |
| --- | --- | --- |
| **Super Admin** | `superadmin@assetsphere.example.com` | Full platform & cross-tenant management (`Apex Global` + `Vanguard BioLabs`) |
| **Organization Admin** | `admin@apex.example.com` | Full tenant configuration, users/RBAC, structure, and audit logs |
| **Asset Manager** | `assets@apex.example.com` | Asset CRUD, check-out/in, transfers, warranties, schedules |
| **Finance Manager** | `finance@apex.example.com` | Depreciation runs, disposals, budget allocation, req approvals |
| **Procurement Officer** | `procurement@apex.example.com` | Vendors, requisitions, POs, goods receipt commissioning |
| **Maintenance Technician** | `tech@apex.example.com` | Work order updates, service hours logging, completion |
| **Inspector** | `inspector@apex.example.com` | Execute digital inspection checklists, manage findings |
| **Viewer** | `viewer@apex.example.com` | Read-only portfolio and analytics dashboards |

---

## Additional Documentation

- [API, Security & RBAC Reference](docs/API_AND_RBAC.md)
- [Database Schema & Migrations](docs/DATABASE_SCHEMA.md)
