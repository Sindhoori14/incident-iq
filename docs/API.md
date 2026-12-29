# IncidentIQ REST API Reference

Base prefix: `/api/v1` (Interactive OpenAPI docs available at `/docs`)

| Group | Method | Endpoint | Auth / Role |
|-------|--------|----------|-------------|
| Health | GET | `/health` | Public |
| Auth | POST | `/api/v1/auth/register` | Public |
| Auth | POST | `/api/v1/auth/login` | Public |
| Auth | POST | `/api/v1/auth/refresh` | Public |
| Auth | POST | `/api/v1/auth/logout` | Public |
| Users | GET / PATCH | `/api/v1/users/me` | Authenticated |
| Users | POST | `/api/v1/users/me/change-password` | Authenticated |
| Orgs | GET / POST | `/api/v1/organizations/members` | Member / Admin |
| Services | GET / POST / PATCH / DELETE | `/api/v1/services` | RBAC |
| Incidents | GET / POST / PATCH / DELETE | `/api/v1/incidents` | RBAC |
| Incidents | POST | `/api/v1/incidents/{id}/transition` | Responder+ |
| Incidents | POST | `/api/v1/incidents/{id}/acknowledge` | Responder+ |
| Incidents | POST | `/api/v1/incidents/{id}/escalate` | Responder+ |
| Incidents | GET / POST | `/api/v1/incidents/{id}/timeline` | Member / Responder+ |
| Incidents | GET | `/api/v1/incidents/export/csv` | Member |
| On-Call | GET / POST / PATCH / DELETE | `/api/v1/oncall` | RBAC |
| Postmortems | GET / POST / PATCH / DELETE | `/api/v1/postmortems` | RBAC |
| Analytics | GET | `/api/v1/analytics/overview` | Member |
| Analytics | GET | `/api/v1/analytics/trends` | Member |
| Audit | GET | `/api/v1/audit-logs` | Admin+ |
| Webhooks | GET / POST / DELETE | `/api/v1/webhooks` | Admin+ |
| Webhooks | POST | `/api/v1/webhooks/ingest/{token}` | Signed Token |
| Status | GET | `/api/v1/status/{org_slug}` | Public |
