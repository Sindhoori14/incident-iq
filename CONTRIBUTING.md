# Contributing to IncidentIQ

Thank you for contributing to **IncidentIQ**!

## Development Workflow

1. Create a feature branch from the latest `main`:
   ```bash
   git checkout main && git pull origin main
   git checkout -b feat/short-description
   ```
2. Keep each pull request focused on a single cohesive change.
3. Follow [Conventional Commits](https://www.conventionalcommits.org/):
   - `feat:` new feature
   - `fix:` bug fix
   - `test:` unit or integration tests
   - `refactor:` code restructuring without behavior change
   - `docs:` documentation updates
   - `chore:` build, CI, or tooling updates
4. Run quality checks before opening a PR:
   - Backend: `ruff check backend` and `pytest backend/tests`
   - Frontend: `npm --prefix frontend run typecheck && npm --prefix frontend test`
5. Open a Pull Request against `main` using the PR template and wait for CI checks.

## Code Standards

- **Backend:** Type annotations on all functions, Pydantic validation on all boundaries, no raw SQL string interpolation.
- **Frontend:** Strict TypeScript (`noImplicitAny`), accessible ARIA labels, reusable UI primitives.
- **Security:** Never commit `.env` files, API keys, passwords, or JWT secrets.
