# IncidentIQ Architecture

## System Overview

```mermaid
flowchart LR
    Web["React + TypeScript SPA"] -->|REST + Bearer JWT| API["FastAPI Backend"]
    Alerts["Prometheus / Monitoring"] -->|HMAC Webhook| API
    Public["Status Page Consumers"] -->|GET /status/:slug| API
    API --> DB[("PostgreSQL 16 / SQLite")]
```

## Backend Layering

1. **API Routers (`app/api/`)** — Request parsing, OpenAPI contracts, RBAC dependencies.
2. **Services (`app/services/`)** — Business logic, SLA calculations, state machine, analytics, on-call rotation.
3. **Models (`app/models/`)** — SQLAlchemy 2.0 ORM definitions with foreign key cascades.
4. **Core (`app/core/`)** — Settings, structured logging, security (bcrypt + JWT), rate limiter, exception handlers.

## Entity Relationship Diagram

```mermaid
erDiagram
    ORGANIZATION ||--o{ MEMBERSHIP : has
    USER ||--o{ MEMBERSHIP : joins
    ORGANIZATION ||--o{ SERVICE : owns
    ORGANIZATION ||--o{ INCIDENT : tracks
    SERVICE ||--o{ INCIDENT : impacts
    INCIDENT ||--o{ INCIDENT_TIMELINE_EVENT : logs
    INCIDENT ||--o| POSTMORTEM : generates
    POSTMORTEM ||--o{ ACTION_ITEM : tracks
    ORGANIZATION ||--o{ ONCALL_SCHEDULE : defines
    ONCALL_SCHEDULE ||--o{ ONCALL_ROTATION : orders
```
