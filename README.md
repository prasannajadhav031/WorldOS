# WORLDOS

**World Operating System** — a global digital twin and interactive
alternative-reality simulation engine. Model the real world, connect its
systems, and simulate the consequences of changing them.

The full specification (PRD, TRD, app flow, UI/UX brief, backend schema,
implementation plan, master agent instructions) lives in
[`WORLDOS.md`](./WORLDOS.md). Agent guidance is in [`AGENTS.md`](./AGENTS.md);
the TASK 01 foundation record is in [`docs/architecture.md`](./docs/architecture.md).

**Status:** TASK 01 + TASK 02 + Phases 2–4 complete (foundation; ontology &
entity registry; data registry/observations/PostGIS; frontend dashboard,
globe Explorer, search, inspector; World Intelligence with licence-verified
World Bank + Ember datasets ingested for India — see `docs/datasets.md`).
All ten phases of `WORLDOS.md` §6.2 are delivered: Phase 10 expanded to six
World Bank countries + three Ember countries, seeded US/CN/BR/DE/JP regions,
added population/GDP trend models, and an optional Celery worker
(`--profile celery`). Standing gaps (see `docs/architecture.md`): no
authentication yet (security report FAILs by design — trusted networks only),
uncalibrated v1 parameters, and deferred datasets (CEA etc.).
§6.2/§7.5 — most systems do not exist yet and nothing is presented as
fabricated data.

## Prerequisites

- Node.js 22+ (developed on Node 26) and npm
- Python 3.12
- Docker Desktop (for the Compose service stack; needs WSL2 on Windows)

## Run locally (native, no Docker)

Backend (SQLite by default):

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
# health: http://localhost:8000/api/v1/health
```

Frontend:

```powershell
cd frontend
npm install
npm run dev   # http://localhost:3000 — shows live backend health
```

## Run with Docker

```powershell
docker compose up --build
# frontend http://localhost:3000 · backend http://localhost:8000/api/v1/health
# PostGIS :5432 · TimescaleDB :5433 · Redis :6379
```

Copy `.env.example` to `.env` and adjust secrets before sharing any instance.

## Verify

```powershell
cd backend;  .venv\Scripts\python -m pytest        # backend tests
cd frontend; npm test; npm run lint; npm run build # frontend tests/lint/build
docker compose config                              # validate Compose wiring
```

## Layout (WORLDOS.md §6.3)

`frontend/` Next.js app · `backend/` FastAPI API · `simulation/` simulation
engine (Phase 5+) · `data/` ingestion pipelines (Phase 2+) ·
`infrastructure/` infra support · `docs/` architecture records ·
`scripts/`, `tests/` cross-cutting helpers.
