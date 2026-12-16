# WORLDOS Backend (FastAPI)

TASK 01 foundation only: app skeleton, `/api/v1/health`, JSON logging,
request-ID middleware, CORS for the frontend, Alembic wiring (no tables yet —
ontology lands in TASK 02), and pytest. See `../WORLDOS.md` §2/§5/§6/§7.

## Local native development (no Docker)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

Then visit http://localhost:8000/docs or `GET /api/v1/health`.
Native default database is SQLite (`WORLDOS_DATABASE_URL` env var overrides).
Tests: `.venv\Scripts\python -m pytest`
Migrations: `.venv\Scripts\alembic upgrade head`

## Docker

From the repo root: `docker compose up --build backend` — Compose overrides
`WORLDOS_DATABASE_URL` to the PostGIS service.
