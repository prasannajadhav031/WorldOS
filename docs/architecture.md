# WORLDOS Architecture — TASK 01 Foundation Record

Companion to the spec in `../WORLDOS.md` (the single source of truth; §6.3's
split `docs/01-*.md` files were intentionally **not** created to avoid two
diverging copies). This file records what TASK 01 (WORLDOS.md §7.5) built and
the decisions/deviations taken, per the "document architectural decisions"
rule (§7.2.16).

## Delivered in TASK 01

- **Repository layout** per §6.3: `frontend/`, `backend/`, `simulation/`,
  `data/`, `infrastructure/`, `docs/`, `scripts/`, `tests/`,
  root `docker-compose.yml`, `.env.example`, `.gitignore`, `README.md`.
- **Frontend:** Next.js 16 + React 19 + TypeScript + Tailwind CSS v4
  (`frontend/`, app shell per §4.5 with §3.2 navigation, §4.3 palette,
  Inter/JetBrains Mono per §4.4). State via Zustand, server-state via
  TanStack Query. Live `GET /api/v1/health` check in the right inspector.
- **Backend:** FastAPI + Pydantic v2 + SQLAlchemy 2 (`backend/app/`),
  `/api/v1/health`, JSON structured logging, `X-Request-ID` middleware, CORS
  for `localhost:3000`, Alembic wired with an intentionally empty initial
  revision (no tables until TASK 02). Runs on Python 3.12.
- **Docker (local dev):** PostGIS 16, TimescaleDB (pg16), Redis 7, backend and
  frontend images; backend health-gated on PostGIS in Compose.
- **Tests:** backend pytest (health/root/request-id); frontend Vitest
  (`lib/api.test.ts`).

## Decisions & deviations

1. **Versions pinned by the installed toolchains, ranges in requirements:**
   frontend package-lock pins Next 16.5.2/React 19.3.1/Tailwind 4.3.3;
   backend `requirements.txt` uses bounded ranges (no lockfile yet — revisit
   when CI exists). `@types/node` raised to ^26 to match the installed
   Node 26 runtime (Vitest 5 requires ≥22 types).
2. **Native dev defaults to SQLite** (`WORLDOS_DATABASE_URL`), so TASK 01 is
   verifiable without Docker; Docker Compose overrides it to PostGIS.
   Production-intent storage remains Postgres/PostGIS/TimescaleDB (§5.15).
3. **CesiumJS/Three.js/MapLibre/Deck.gl, Mesa/SimPy/etc. not yet installed** —
   added in the phases that use them (Phase 3 globe, Phase 5+ simulation) to
   avoid unused heavy dependencies (§7.2.19). The §2.2 list assigns no engine
   roles; that decision (globe = CesiumJS or equivalent per §4.6) is recorded
   here when made in Phase 3.
4. **Graph storage:** PostgreSQL relationship tables first; Neo4j deferred
   until workload justifies it (§2.2, §5.15).
5. **Health path** `GET /api/v1/health` is a TASK 01 addition (not in §2.6's
   list) required by §7.5's "API health endpoint" deliverable.

## TASK 02 — World Ontology and Entity Registry (delivered)

Implemented per §7.5/§5.4–5.6/§5.9/§2.6, verified on both SQLite (tests +
migration cycle) and the full Docker stack (PostGIS):

- **Models + migration** `a3b6e318cd1d`: `world_layers`, `entity_types`,
  `physical_variables`, `geographic_regions`, `world_entities`,
  `dependency_edges`. UUID keys; `DataStatus` enum
  (OBSERVED/ESTIMATED/SIMULATED/UNKNOWN, §5.13); JSONB-variant columns.
- **Seed** (`app/db/seed.py`, idempotent on startup): the 12 layers (§1.6),
  40 standard entity types, 36 core variables (incl. the §1.8 MVP energy
  set), and the single `global`/Earth root region. **No entities or
  observations are seeded** — the registry starts truthfully empty.
- **APIs** (routers in `app/api/{world,entities,variables}.py`, logic in
  `repositories/` + `services/registry_service.py`):
  `GET /world/overview` (live DB counts), `GET /world/layers` (+ detail with
  types/variables), `GET|POST /world/regions`, `GET /entities` (filters:
  type/country/status/search, limit/offset), `GET|POST|PATCH /entities/...`,
  `GET /entities/{id}/relationships`, `GET /variables[/{id}|/metadata|/history]`.
  Unknown FK references → 422, duplicate `region_code` → 409, missing
  resources → 404; coordinate/confidence ranges validated by schemas.
- **Decisions/deviations:** `POST /world/regions` added (not in §2.6's list)
  because regions must be creatable through the registry; `geometry` stays
  GeoJSON until the Phase 2 PostGIS geospatial service (§5.15);
  `dependency_edges` is schema + read API only — population is Phase 6;
  variable `history` returns `[]` until Phase 2/4 ingestion (no fabricated
  values); backend Compose command now runs `alembic upgrade head` on boot.
- **Docker limitation resolved:** WSL2 + Docker Desktop are running; the
  full stack was built and verified (`/world/overview` → 12 layers, 40
  types, 36 variables, 1 region, 0 entities on PostGIS).

## Known limitations (honest status)
- Frontend↔backend connectivity is verified at the API/config/unit level and
  by the in-browser health panel; no browser-driven E2E run yet (Phase 9).
- TASK 02 geometry is GeoJSON in JSON columns, not a PostGIS `geometry`
  column — spatial types/indexes arrive with the Phase 2 geospatial service.
- Observations/time-series storage (TimescaleDB hypertables, §5.7) and data
  sources/licensing (§5.8) are Phase 2/4, not TASK 02.
- No datasets are selected/licensed yet (§1.8) — Phases 4–5 are blocked on
  that decision, not on code.
