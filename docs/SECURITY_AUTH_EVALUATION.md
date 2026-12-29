# Authentication Storage & Cookie Migration Evaluation

## Current Design (v1.0)
- **Access token:** Short-lived JWT (`30m`) sent via `Authorization: Bearer <token>`.
- **Refresh token:** Long-lived JWT (`7d`), stored SHA-256 hashed in `refresh_tokens`, rotated on every refresh, revoked on logout.
- **Client storage:** `localStorage` with a shared in-flight refresh promise mutex (`frontend/src/lib/api.ts`) preventing parallel rotation logouts.

## Trade-off Analysis: `localStorage` vs. `HttpOnly` Cookies

| Criterion | Current (`Bearer` + `localStorage`) | Target (`HttpOnly; Secure; SameSite=Lax` Cookies) |
|---|---|---|
| XSS token theft | Vulnerable if XSS exists | Mitigated (JS cannot read cookies) |
| CSRF exposure | Immune (browsers don't auto-attach `Authorization`) | Requires CSRF token or strict `SameSite=Lax`/`Strict` + Origin check |
| Cross-origin SPA dev | Zero friction | Requires `credentials: "include"` + exact CORS origins |
| Logout revocation | Server-side refresh revocation | Server-side revocation + `Set-Cookie: Max-Age=0` |

## Recommended Migration Path (No Breaking Regressions)
1. Serve API and SPA behind a single reverse proxy origin (e.g., `/api` proxied by Nginx).
2. Issue refresh token via `Set-Cookie: iq_refresh=...; HttpOnly; Secure; SameSite=Lax; Path=/api/v1/auth`.
3. Keep short-lived access token in **memory only** (React state) hydrated on boot via `/auth/refresh`.
4. Add CSRF double-submit header or strict `Origin` header validation on state-changing routes.
5. Maintain `Authorization: Bearer` support for CLI/API automation clients.
