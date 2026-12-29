# IncidentIQ

**IncidentIQ** is a production-grade, full-stack **engineering incident management, on-call scheduling, SLA tracking, and postmortem platform** built for a 2027 Computer Science graduate portfolio.

![Stack](https://img.shields.io/badge/Frontend-React%20%7C%20TypeScript%20%7C%20Tailwind-6366f1)
![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20SQLAlchemy%202.0-10b981)
![Auth](https://img.shields.io/badge/Auth-JWT%20%2B%20RBAC-f59e0b)
![Tests](https://img.shields.io/badge/Tests-Pytest%20%2B%20Vitest-0ea5e9)

## Key Features

- **Multi-Tenant Workspace RBAC:** `owner`, `admin`, `responder`, and `viewer` roles with strict organization isolation.
- **JWT Authentication with Refresh Rotation:** bcrypt password hashing, revocable refresh tokens, and automatic token refresh.
- **Incident Lifecycle State Machine:** Validated transitions across `investigating`, `identified`, `monitoring`, `resolved`, and `reopened`.
- **SLA Policy Engine:** Automatic acknowledge and resolve deadlines with breach detection for `SEV-1` through `SEV-4`.
- **On-Call Rotations:** Deterministic round-robin schedule engine computing the live active responder.
- **Blameless Postmortems:** Root cause, impact, lessons learned, and interactive remediation action items.
- **Reliability Analytics:** Live **MTTA**, **MTTR**, SLA compliance rate, 14-day trend charts, and severity breakdown.
- **Alert Webhooks:** Provisionable ingest tokens with constant-time HMAC-SHA256 signature verification.
- **Public Status Page:** Unauthenticated `/api/v1/status/{org_slug}` endpoint computing overall service health.
- **Modern Accessible UI:** Dark/light theme persistence, responsive mobile drawer, CSV export, and `Ctrl+K` command palette.

## Architecture & Docs

- [DEVELOPMENT_ROADMAP.md](./DEVELOPMENT_ROADMAP.md) — Complete 100-PR engineering roadmap
- [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) — System & ER diagrams (Mermaid)
- [docs/API.md](./docs/API.md) — REST API reference
- [docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md) — Docker & manual deployment guide
- [CONTRIBUTING.md](./CONTRIBUTING.md) — Branch & commit conventions

## Quick Start

### Backend
```bash
cd backend
pip install -r requirements-dev.txt
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

Demo login after seeding: `demo@incidentiq.dev` / `IncidentIQ2026!`

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Running Tests

```bash
# Backend lint & tests
ruff check backend/app backend/tests
pytest backend/tests

# Frontend typecheck & tests
npm --prefix frontend run typecheck
npm --prefix frontend test -- --run
```

## License

[MIT](./LICENSE)
