# AssetSphere

**Enterprise Asset Management Platform** — Production-grade multi-tenant SaaS for managing organizational assets across their full lifecycle: acquisition & procurement, assignment & transfers, preventive/corrective maintenance, straight-line & declining-balance depreciation, warranties & vendor contracts, digital inspections, analytics, and audit compliance.

## Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts
- **Auth & Security:** JWT access tokens + rotating refresh tokens, Argon2 password hashing, 8-role RBAC with granular permissions, strict tenant isolation
- **Testing:** Pytest, Vitest, Playwright
- **Infrastructure:** Docker, Docker Compose, GitHub Actions
