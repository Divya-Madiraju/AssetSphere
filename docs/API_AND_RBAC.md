# AssetSphere API, Security & RBAC Reference

## Base URL & Interactive Documentation

- **API v1 Prefix:** `/api/v1`
- **Swagger UI:** `/docs`
- **ReDoc:** `/redoc`
- **OpenAPI JSON:** `/api/v1/openapi.json`

## Authentication & Token Rotation

- **Password Hashing:** Argon2id (`argon2-cffi`)
- **Access Tokens:** Short-lived HS256 JWT (`ACCESS_TOKEN_EXPIRE_MINUTES=15`) carrying `sub`, `org`, `role`, `type=access`
- **Refresh Tokens:** Rotating opaque tokens hashed (`SHA-256`) in `refresh_tokens` with `family_id` tracking (`REFRESH_TOKEN_EXPIRE_DAYS=7`)
- **Replay / Reuse Detection:** Presenting an already-rotated refresh token revokes the entire `family_id` session chain immediately (`401 Unauthorized`)
- **Tenant Override Header:** Only `super_admin` may supply `X-Organization-ID` to scope queries to a target tenant; non-super-admins receive `403 Forbidden`

## Security Headers & Storage Controls

`SecurityHeadersMiddleware` attaches:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- `Cache-Control: no-store` on `/api/*` endpoints

Uploaded files (`POST /api/v1/files`) validate extension allowlists, MIME types, size limits, sanitize filenames, compute SHA-256 digests, and enforce path containment via `Path.relative_to`.

---

## 8-Role RBAC Matrix

| Role | Scope & Granted Permissions |
| --- | --- |
| `super_admin` | All permissions (`orgs:manage` + every tenant permission across organizations) |
| `org_admin` | All permissions except `orgs:manage` within own organization |
| `asset_manager` | `users:read`, `structure:read|write`, `assets:read|write|transfer|dispose|import`, `maintenance:read|write`, `procurement:read|write`, `finance:read`, `warranties:read|write`, `inspections:read|write`, `analytics:read`, `reports:export`, `notifications:read`, `files:read|write` |
| `finance_manager` | `structure:read`, `assets:read|dispose`, `maintenance:read`, `procurement:read|approve`, `finance:read|write`, `warranties:read`, `analytics:read`, `reports:export`, `audit:read`, `notifications:read`, `files:read|write` |
| `procurement_officer` | `structure:read`, `assets:read|write`, `procurement:read|write`, `finance:read`, `warranties:read|write`, `analytics:read`, `reports:export`, `notifications:read`, `files:read|write` |
| `maintenance_technician` | `structure:read`, `assets:read`, `maintenance:read|write|complete`, `warranties:read`, `inspections:read`, `notifications:read`, `files:read|write` |
| `inspector` | `structure:read`, `assets:read`, `maintenance:read|write`, `inspections:read|write|execute`, `warranties:read`, `notifications:read`, `files:read|write` |
| `viewer` | Read-only: `structure:read`, `assets:read`, `maintenance:read`, `procurement:read`, `finance:read`, `warranties:read`, `inspections:read`, `analytics:read`, `notifications:read`, `files:read` |

---

## API Modules (`/api/v1`)

- **Auth (`/auth`):** `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `POST /logout-all`, `GET /me`, `POST /change-password`, `GET /roles`
- **Organizations (`/organizations`):** `GET ""`, `POST ""`, `GET /current`, `PATCH /current`, `PATCH /{organization_id}`
- **Users & Preferences (`/users`):** `GET ""`, `POST ""`, `PATCH /{user_id}`, `GET /me/dashboard-preferences`, `PUT /me/dashboard-preferences`
- **Organization Structure:** `GET|POST /departments`, `PATCH|DELETE /departments/{id}`, `GET|POST /locations`, `PATCH|DELETE /locations/{id}`, `GET|POST /categories`, `PATCH|DELETE /categories/{id}`
- **Assets (`/assets`):** `GET|POST ""`, `GET /export/csv`, `POST /import/csv`, `GET|PATCH /{id}`, `POST /{id}/checkout|checkin|transfer|retire`, `GET /{id}/timeline`, `GET /{id}/qr`, `GET /{id}/barcode`
- **Maintenance (`/maintenance`):** `GET|POST /schedules`, `PATCH /schedules/{id}`, `POST /schedules/run-automation`, `GET|POST /work-orders`, `PATCH /work-orders/{id}`, `POST /work-orders/{id}/complete`, `GET|POST /work-orders/{id}/logs`, `GET /analytics`
- **Procurement (`/procurement`):** `GET|POST /vendors`, `PATCH /vendors/{id}`, `GET|POST /budgets`, `PATCH /budgets/{id}`, `GET|POST /requisitions`, `POST /requisitions/{id}/submit`, `POST /requisitions/{id}/decide`, `GET|POST /purchase-orders`, `POST /purchase-orders/{id}/receive`
- **Finance (`/finance`):** `GET /summary`, `GET /assets/{id}/schedule`, `GET /depreciation-entries`, `POST /depreciation-runs`, `GET /assets/{id}/disposal-preview`, `POST /assets/{id}/dispose`, `GET /disposals`
- **Warranties (`/warranties`):** `GET /summary`, `POST /alerts/sweep`, `GET|POST ""`, `GET|POST /contracts`, `POST /contracts/{id}/renew`, `GET|POST /claims`, `PATCH /claims/{id}`
- **Inspections (`/inspections`):** `GET /compliance`, `GET|POST /templates`, `GET|POST ""`, `POST /{id}/execute`, `GET /corrective-actions`, `PATCH /corrective-actions/{id}`
- **Governance & Files:** `GET /analytics/overview`, `GET /reports/{type}?format=pdf|xlsx|csv`, `GET /search?q=`, `GET /audit-logs`, `GET /notifications`, `GET /notifications/unread-count`, `POST /notifications/{id}/read`, `POST /notifications/read-all`, `GET|POST /files`, `GET /files/{id}/download`, `DELETE /files/{id}`
