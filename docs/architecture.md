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

## Phase 2 — Backend/Data Foundation (delivered)

Per §6.2 Phase 2 (Postgres/PostGIS/TimescaleDB services and migrations were
already in place from TASK 01/02):

- **Data-source registry** (§5.8): `data_sources`, `ingestion_jobs`,
  `data_quality_reports` — CRUD-lite APIs under `/data-sources` (unique
  provider+dataset → 409), nested job/quality endpoints, and
  `GET /data-sources/{id}/provenance` (live counts). No datasets are seeded:
  licensing decisions (§1.8) precede any real ingestion.
- **Observations** (§5.7): immutable `observations` + one-to-one
  `observation_metadata` (no PATCH/DELETE by design). Service enforces
  §5.16 — variable/source/entity/region references must resolve (422), unit
  falls back to the variable definition and is required, confidence 0..1,
  status defaults OBSERVED and stays distinct from ESTIMATED/SIMULATED.
  `GET /variables/{id}/history` now returns real chronological observations.
- **PostGIS**: `geom GEOMETRY(4326)` columns on regions/entities via
  migration `473ea1e514b0` (extension, GeoJSON backfill, GiST indexes);
  GeoJSON writes sync server-side with `ST_GeomFromGeoJSON`;
  `?bbox=minlon,minlat,maxlon,maxlat` filtering uses `ST_Intersects` on
  Postgres and a GeoJSON fallback on SQLite. A custom dialect `TypeDecorator`
  (`app/models/registry.py:GeomType`) avoids GeoAlchemy2's SpatiaLite hooks
  on SQLite.
- **TimescaleDB**: migration converts `observations` to a hypertable on
  `observed_at` inside a guarded DO block — the plain PostGIS image lacks
  the extension, so on the primary DB it warns and skips; the dedicated
  TimescaleDB service was probe-verified to create hypertables. Moving
  observations to a Timescale-backed engine is deferred until ingestion
  volume exists (documented deviation, single-engine app for now).
- **Ingestion lifecycle**: completing a job stamps the source's
  `last_ingested_at` from the recorded run (§5.8).

Verified: 35 backend tests (SQLite), migration upgrade/downgrade cycle, and
the full Docker stack on PostGIS (source + observation + history +
provenance + PostGIS bbox round-trip).

## Phase 3 — Frontend Foundation (delivered)

Per §6.2 Phase 3, over the TASK 01 shell:

- **Interactive Earth** (`components/world-map.tsx`): MapLibre GL 6 with
  globe projection (`setProjection({type: "globe"})`, mercator fallback),
  tokenless OpenStreetMap raster tiles (@attribution shown), NavigationControl.
  **Engine decision:** §2.2 lists CesiumJS/Three.js/MapLibre/Deck.gl without
  assigned roles and §4.6 allows "CesiumJS or equivalent" — MapLibre was
  chosen for Phase 3 because it needs no Cesium asset pipeline or Ion token
  and its GeoJSON clustering directly implements §4.6 level-of-detail
  (clusters expand on zoom; never all points). Cesium can replace the viewer
  behind the same component props in a later phase.
- **World Explorer** (§3.4 Screen 05, `features/world-explorer/`): layer
  selector with live per-layer entity counts, entity list (capped at 1000
  with an explicit truncation note), plotted-vs-listed counts, no-coordinate
  entities listed but not plotted.
- **Dashboard** (§3.4 Screen 04, `components/dashboard.tsx`): live registry
  counts from `/world/overview` — explicitly labelled registry state, not
  world statistics (indicators are Phase 4); 12 layer shortcuts into Explorer;
  recent entities.
- **Systems** (§3.4 Screen 07, `features/entity-registry/`): twelve layers
  with entity types, core variables, and registered entities from the API.
- **Global search** (§4.5 top bar, `components/global-search.tsx`): backend
  `q` search (≥2 chars) with explicit empty/error states; selecting a result
  opens the inspector in Explorer.
- **Entity inspector** (§3.4 Screen 08, `components/entity-inspector.tsx`):
  full registry record, data-status labelling, attributes, and recent
  observations with source provenance; explicit empty states throughout.
- **Data Sources** (§3.4 Screen 14): live Phase 2 registry list with licence
  and last-ingested freshness. Remaining sections (Intelligence, Simulation
  Lab, Scenarios, Timeline, Research, Settings) are honest phase placeholders.
- **Backend tweak:** entity responses now include `entity_type_code/name`
  and `layer_id/code/name` (eager-loaded relationships) for the UI.

Verified: Vitest 9 + typecheck + lint + production build; backend 35 tests;
Docker stack rebuild (frontend HTTP 200, API OK, no errors in logs). The
WebGL map itself needs a browser and was not driven end-to-end (no E2E yet).

## Phase 4 — World Intelligence (delivered)

Per §6.2 Phase 4, scoped to the §1.8 MVP slice (India; Energy + Economy +
Environment). Full catalogue/mappings/licence citations: `docs/datasets.md`.

- **Dataset catalogue** (`backend/app/ingestion/catalogue.py`): two
  licence-verified sources seeded as registry definitions (no data until
  ingested) — World Bank WDI (CC BY 4.0, values `ESTIMATED`) and Ember
  electricity generation via OWID (CC BY 4.0, values `OBSERVED`, TWh→GWh).
  Two candidate WB indicators (`EN.ATM.CO2E.KT`, `EG.FIN.RNEW.ZS`) were
  verified **deleted/invalid on the current API during live bring-up** and
  are deliberately unmapped. CEA/fuel/weather/price/tax series are
  documented-deferred (no verified machine-readable licence yet).
- **Ingestion** (`connectors.py`, `services/ingestion_service.py`):
  injectable fetchers (tests use fakes; live runs verified), nulls skipped
  never zero-filled, idempotent dedupe by variable/source/region/timestamp,
  job lifecycle + auto quality report per run, `last_ingested_at` stamping.
  Trigger: `POST /data-sources/{id}/ingest` (502 with failed job recorded
  on total connector failure).
- **Indicator services** (`/analytics/global` = global-region only,
  `/analytics/regions/{id}`, `.../variables/{id}/series`): latest value per
  variable with unit/status/date/source (§4.7); India observations are
  never presented as global values. `/analytics/dependency-impact` remains
  Phase 6 (not implemented).
- **Frontend** (`features/world-intelligence/`): regional filtering, sourced
  indicator cards with status chips, dependency-free SVG history chart,
  dataset catalogue panel; explicit empty states (no invented numbers).
- **Live verification (Docker/PostGIS):** WDI ingested 302 observations
  (6 variables), Ember 41 (electricity generation 1984–2025); re-runs are
  fully duplicate-skipped. India analytics returns 7 indicators (GDP,
  inflation, unemployment, population, forest, PM2.5, electricity
  generation) with correct statuses/sources.

## Known limitations (honest status)
- Frontend↔backend connectivity is verified at the API/config/unit level and
  by the in-browser health panel; no browser-driven E2E run yet (Phase 9).
- Observations live in the primary (PostGIS) database; the TimescaleDB
  hypertable conversion is guarded in the migration and activates only
  against a Timescale-backed database (see Phase 2 section). Phase 4
  ingested World Bank WDI + Ember series for India; CEA/fuel/weather/price/
  tax series remain deferred pending verified licensing (docs/datasets.md).
- No datasets are selected/licensed yet (§1.8) — Phases 4–5 are blocked on
  that decision, not on code.
