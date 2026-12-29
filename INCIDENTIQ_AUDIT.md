# IncidentIQ Production-Readiness Audit Report

**Audit Date:** 2026-12-29  
**Auditor:** Senior Full-Stack & Security Audit  
**Repository:** https://github.com/Sindhoori14/incident-iq  
**Scope:** Backend FastAPI API, database models & migrations, authentication/RBAC, multi-tenant isolation, webhooks, SLA & analytics engines, frontend React/TypeScript SPA, CI/CD, Docker Compose, and test coverage.

---

## Executive Summary

While IncidentIQ's core structure compiles cleanly and passes its baseline tests (`22/22` Pytest, `6/6` Vitest, `0` Ruff errors, `0` TypeScript errors), a line-by-line audit uncovered **genuine security vulnerabilities, multi-tenant isolation gaps, production runtime bugs, and missing pieces** that **must** be fixed before treating the platform as production-ready.

### Findings Count
| Severity | Count |
|---|---:|
| **Critical** | 2 |
| **High** | 6 |
| **Medium** | 6 |
| **Low** | 4 |

---

## Critical Findings

### C-1. Webhook HMAC Signature Verification Is Optional and Uses the Wrong Secret
- **Location:** `backend/app/api/webhooks.py:128-132`, `backend/app/api/webhooks.py:73`
- **Issue:**
  1. Signature verification is wrapped in `if x_webhook_signature is not None:`. Any caller who omits `X-Webhook-Signature` completely bypasses HMAC authentication.
  2. When the header *is* supplied, the handler calls `verify_signature(hook.signing_secret_hash, raw_body, x_webhook_signature)` — checking against the **SHA-256 hash** of the secret instead of the actual secret issued to the client. Legitimate integrations signing with `signing_secret` fail with `401`.
  3. There is **no replay protection** (no timestamp header, clock-skew check, or signed timestamp payload).
- **Remediation:** Store webhook signing secrets reversibly encrypted (or dedicated secret storage via Fernet derived from config key) rather than one-way hash, **require** `X-Webhook-Signature` and `X-Webhook-Timestamp` on every `/ingest/{token}` call, reject stale timestamps (`> 5 minutes`), and verify HMAC-SHA256 over `f"{timestamp}.".encode() + raw_body` in constant time.

### C-2. Privilege Escalation in Organization Member Management
- **Location:** `backend/app/api/organizations.py:86-136`
- **Issue:**
  1. In `update_member_role()`, the check `if target.role == OrgRole.OWNER and membership.role != OrgRole.OWNER` prevents modifying an existing `OWNER`, **but does NOT prevent an `ADMIN` from passing `role: "owner"`** and promoting themselves or any member to `OWNER`.
  2. In `remove_member()`, there is no guard preventing an `ADMIN` from deleting an `OWNER`.
- **Remediation:** Reject `payload.role == OrgRole.OWNER` unless `membership.role == OrgRole.OWNER`, and reject removing any `OWNER` unless the actor is an `OWNER` (and prevent removing the last `OWNER`).

---

## High Findings

### H-1. Cross-Organization Tenant Isolation Gaps (IDOR on Foreign References)
- **Locations:**
  - `backend/app/services/incident_service.py:119` (`create_incident`: unvalidated `assignee_id`)
  - `backend/app/services/incident_service.py:195` (`update_incident`: unvalidated `service_id`)
  - `backend/app/services/incident_service.py:279` (`assign_incident`: checks `db.get(User, assignee_id)` globally instead of org membership)
  - `backend/app/services/oncall_service.py:81-82`, `110-111` (`create_schedule`/`update_schedule`: accepts arbitrary `user_id`s from other organizations and leaks their `full_name` and `email` in `serialize_schedule`)
  - `backend/app/api/postmortems.py:152`, `176` (`add_action_item`/`update_action_item`: unvalidated `owner_id`)
  - `backend/app/api/webhooks.py:70` (`create_webhook`: unvalidated `service_id`)
- **Remediation:** Add shared membership/service validation helpers asserting every referenced `user_id` belongs to `Membership` for `organization_id` and every `service_id` belongs to `Service` for `organization_id`.

### H-2. Production Config Allows Weak Hardcoded JWT Secret
- **Location:** `backend/app/core/config.py:25`
- **Issue:** `JWT_SECRET_KEY` defaults to a publicly known string even when `APP_ENV=production`.
- **Remediation:** Add a Pydantic `model_validator` that raises `ValueError` if `APP_ENV == "production"` and `JWT_SECRET_KEY` is the default value or shorter than 32 characters.

### H-3. Missing PostgreSQL Driver (`psycopg2-binary`) in `backend/requirements.txt`
- **Location:** `backend/requirements.txt`, `docker-compose.yml:27`, `.env.example:10`
- **Issue:** Docker Compose and `.env.example` configure `DATABASE_URL=postgresql+psycopg2://...`, but `psycopg2-binary` is not listed in `backend/requirements.txt`. Running the backend container against PostgreSQL will fail immediately with `ModuleNotFoundError: No module named 'psycopg2'`.
- **Remediation:** Add `psycopg2-binary>=2.9.9` to `backend/requirements.txt`.

### H-4. Missing Initial Alembic Migration Revision
- **Location:** `backend/migrations/` (no `versions/` directory or revision script exists)
- **Issue:** `alembic upgrade head` is currently a no-op; schema creation relies exclusively on `Base.metadata.create_all(bind=engine)` inside FastAPI lifespan.
- **Remediation:** Generate and commit an explicit initial Alembic migration revision creating all tables, constraints, and indexes.

### H-5. Audit Logging Service Is Never Invoked
- **Location:** `backend/app/services/audit_service.py`
- **Issue:** `record_audit_event()` is implemented and `GET /api/v1/audit-logs` exists, **but zero API routes call `record_audit_event()`**. Audit logs remain permanently empty.
- **Remediation:** Wire `record_audit_event()` into sensitive mutations (member invite/role change/removal, incident create/transition/delete, service delete, webhook create/delete, password change).

### H-6. Daily Analytics Trend Omits Incidents Resolved Inside Window If Created Earlier
- **Location:** `backend/app/services/analytics_service.py:69-82`
- **Issue:** `compute_daily_trends()` filters `WHERE Incident.created_at >= start`. An incident opened 20 days ago and resolved 2 days ago is silently dropped from the 14-day `resolved` trend count.
- **Remediation:** Query `or_(Incident.created_at >= start, Incident.resolved_at >= start)` and only increment `opened_map` when `created_at >= start`.

---

## Medium Findings

### M-1. CSV Formula Injection in Incident Export
- **Location:** `backend/app/services/incident_service.py:397-410`
- **Issue:** User-controlled fields (`title`, `service_name`, `assignee_name`) starting with `=`, `+`, `-`, or `@` are exported raw, allowing spreadsheet formula execution when opened in Excel/Sheets.
- **Remediation:** Prefix cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r` with a single quote `'`.

### M-2. Unbounded Memory Growth in In-Memory Rate Limiter
- **Location:** `backend/app/core/rate_limit.py:19`
- **Issue:** `_hits` stores a `deque` per unique client IP forever and never evicts inactive keys.
- **Remediation:** Periodically prune expired IP buckets once dictionary size exceeds a threshold (e.g., 1,000 entries). Note in docs that multi-worker deployments should use Redis or ingress rate limiting.

### M-3. Concurrent Refresh-Token Rotation Race in Frontend API Client
- **Location:** `frontend/src/lib/api.ts:39-58`
- **Issue:** If two requests fail with `401` simultaneously, both invoke `tryRefresh()` using the same refresh token. The first rotates and revokes it; the second gets `401` and calls `clearTokens()`, forcibly logging the user out.
- **Remediation:** Deduplicate concurrent refreshes with a shared module-level `refreshPromise`.

### M-4. Missing Incident Escalation Guard on Resolved Incidents
- **Location:** `backend/app/services/incident_service.py:297-319`
- **Issue:** `escalate_incident()` allows escalating a `RESOLVED` incident, mutating its severity and SLA deadlines after closure.
- **Remediation:** Raise `ValidationAppError` when attempting to escalate a resolved incident.

### M-5. Frontend Missing Error States & Full Admin Controls
- **Locations:** `frontend/src/pages/DashboardPage.tsx`, `frontend/src/pages/StatusPage.tsx`, `frontend/src/pages/SettingsPage.tsx`
- **Issue:** `DashboardPage` and `StatusPage` silently return `null` on fetch failure instead of showing an error banner with retry. `SettingsPage` lists members and webhooks but lacks UI actions to remove members, update roles, or delete webhooks.

### M-6. Historical GitHub Actions CI Failures Not Gated Before Merge
- **Evidence:** `gh run list` showed failures on earlier PRs (e.g., PR #96 `Backend CI` failed on Ruff lint errors; PR #93 `Frontend CI` failed because no test files existed yet). While the latest `main` commit (`PR #101`) passes both `Backend CI` and `Frontend CI`, earlier merges did not wait for green status checks.
- **Remediation:** Enforce waiting for passing CI checks on all subsequent audit-fix PRs and document branch protection setup.

---

## Low Findings

### L-1. N+1 Queries in Incident, Timeline, Audit, and On-Call Serializers
- **Locations:** `incident_service.py:45-53`, `incident_service.py:332-333`, `audit.py:27-28`, `oncall_service.py:44-45`
- **Impact:** Fine for small teams, but scales linearly with round-trips per page. Can be optimized with SQLAlchemy `selectinload`/`joinedload` or batched ID maps.

### L-2. Duplicate `docker-compose.yml` `env_file` Reference
- **Location:** `docker-compose.yml:24-25`
- **Issue:** Uses `.env.example` directly instead of optional `.env` (`env_file: [{ path: .env, required: false }]`).

### L-3. `localStorage` JWT Storage Trade-off
- **Location:** `frontend/src/lib/api.ts:21-37`
- **Impact:** Convenient for SPA + cross-origin dev, but susceptible to XSS token theft if any script injection were introduced. Prefer `HttpOnly; Secure; SameSite=Lax` cookies in high-security production deployments.

### L-4. Incident Key Race Condition Under Concurrent Creation
- **Location:** `backend/app/services/incident_service.py:36-42`
- **Issue:** `_next_incident_key()` uses `COUNT(*) + 1` in a loop without database sequence locking; simultaneous requests can hit the `UNIQUE` constraint on `incident_key`.

---

## Verification Scope Matrix

| Area | Status | Notes |
|---|---|---|
| Backend Unit & Integration Tests (`pytest`) | **Verified** | Runs in-memory SQLite; needs expanded negative/security tests |
| Backend Lint (`ruff check`) | **Verified** | `0` errors on `main` |
| Frontend Typecheck / Vitest / Build | **Verified** | `tsc --noEmit`, `vitest --run`, `vite build` pass |
| GitHub Actions CI (`main` @ PR #101) | **Verified** | Both `Backend CI` and `Frontend CI` succeeded on `main` |
| PostgreSQL 16 Live Runtime | **Not Tested** | No PostgreSQL instance installed locally |
| Docker Compose Clean Boot | **Not Tested** | `docker` CLI is not installed on this host |
| Live Browser E2E Across All 8 Pages | **Not Tested** | Automated E2E (Playwright) not configured in repo |
