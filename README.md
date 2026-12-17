# WORLDOS — World Operating System

**A global digital twin and interactive alternative-reality simulation engine.**

> Model the real world, connect its systems, and simulate the consequences of changing them.

WORLDOS maintains a continuously updated, provenance-tracked representation
of the real world (the **Baseline World**) and lets users branch it into
isolated **Alternative Worlds** — change a policy or variable, run the
registered models through the dependency graph, and compare the simulated
outcome against baseline, with every number carrying its unit, timestamp,
source, and data status (`OBSERVED` / `ESTIMATED` / `SIMULATED` / `UNKNOWN`).

**Final project principle** (from the spec): *Model what can be measured.
Estimate what can be inferred. Simulate what can be explained. Connect what
can be validated. Identify what remains unknown.*

---

## Contents

- [Status](#status--all-ten-spec-phases-delivered)
- [Quick start](#quick-start)
- [Try the reference experiment (§1.8)](#try-the-reference-experiment-§18-electricity-tax-cut)
- [Verify the build](#verify-the-build)
- [Project layout](#project-layout)
- [Architecture](#architecture)
- [Frontend guide](#frontend-guide)
- [Backend API reference](#backend-api-reference)
- [Ontology & data integrity](#ontology--data-integrity)
- [Datasets & licences](#datasets--licences)
- [Models & simulation engine](#models--simulation-engine)
- [Validation & reliability](#validation--reliability-phase-9)
- [Delivery history (all changes, phase by phase)](#delivery-history--all-changes-phase-by-phase)
- [Security warning & known limitations](#security-warning--known-limitations)
- [Documentation index](#documentation-index)

---

## Status — all ten spec phases delivered

The full specification (PRD, TRD, app flow, UI/UX brief, backend schema,
implementation plan, master agent instructions — 2,190 lines) lives in
[`WORLDOS.md`](./WORLDOS.md). Implementation followed its phase order
strictly; every phase below is built and verified at least to a working
vertical slice:

| Phase | Scope | State |
|---|---|---|
| 0–1 / TASK 01 | Foundation: repo, Docker, frontend/backend skeletons, health endpoint, logging, test config | ✅ |
| TASK 02 / Phase 1 | World ontology (12 layers, 40 entity types, 36 variables), entity registry, regions, data-status classifications | ✅ |
| Phase 2 | Data layer: PostGIS/TimescaleDB services, data-source registry, immutable observations + provenance, geo APIs | ✅ |
| Phase 3 | Frontend: app shell, dashboard, interactive globe (MapLibre), global search, entity inspector | ✅ |
| Phase 4 | World Intelligence: licence-verified World Bank + Ember ingestion (IN/US live), indicator services, charts | ✅ |
| Phase 5 | Domain simulation: model registry, 4 initial energy/economy/environment models, backtest validation | ✅ |
| Phase 6 | Dependency engine: registry, graph traversal with delays + damped feedback, impact analytics, visualization | ✅ |
| Phase 7 | Alternative Reality Engine: scenarios, interventions, async orchestrator runs, checkpoints, compare | ✅ |
| Phase 8 | Results & analytics: stored comparisons, impact timeline, geo-impact, explanations, uncertainty sweeps, exports/reports | ✅ |
| Phase 9 | Validation & reliability: holdout backtests, calibration (new versions), sensitivity, reproducibility, data-quality/performance/security reports | ✅ |
| Phase 10 | Global expansion: 6-country WDI + 3-country Ember catalogue, 2 trend models, optional Celery workers | ✅ |

> ⚠️ **Security warning:** there is **no authentication, RBAC, or rate
> limiting yet** (the built-in security report FAILs on this by design).
> Run this only on trusted local networks until auth lands. See
> [Security warning & known limitations](#security-warning--known-limitations).

## Quick start

### Prerequisites (versions verified during development)

| Tool | Version used | Needed for |
|---|---|---|
| Node.js + npm | Node 26.15 / npm 11 (22+ should work) | Frontend |
| Python | 3.12.10 (`py -3.12`) | Backend + simulation tests |
| Docker Desktop | CLI 29.x (needs WSL2 on Windows 10 Home) | Full-stack runs |
| Git | 2.56 | Version control |

Windows note: if `git`/`py`/`docker` don't resolve in an existing shell after
installing, refresh PATH from the registry:
`$env:Path = [System.Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path','User')`

### Option A — Docker (recommended, full stack)

```powershell
docker compose up --build
# Frontend  http://localhost:3000
# Backend   http://localhost:8000/api/v1/health   (docs at /docs)
# PostGIS :5432 · TimescaleDB :5433 · Redis :6379
```

On boot the backend container runs `alembic upgrade head` and idempotently
seeds ontology/catalogue/model definitions. Stop with `docker compose down`
(data volumes persist; `-v` wipes them).

**Optional distributed execution (Celery worker):**

```powershell
$env:WORLDOS_EXECUTION_BACKEND = "celery"
docker compose --profile celery up --build
```

Scenario runs are then dispatched to the worker container via Redis instead
of the in-process background task (same code path either way).

### Option B — Native local development (no Docker)

Backend (SQLite by default; Docker/Postgres overrides via env):

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
# http://localhost:8000/docs · GET /api/v1/health
```

Frontend (separate terminal):

```powershell
cd frontend
npm install
npm run dev   # http://localhost:3000
```

### Environment variables

Copy [`.env.example`](./.env.example) to `.env` and adjust secrets before
sharing any instance. Key variables: `WORLDOS_DATABASE_URL` (native default
SQLite; Compose overrides to PostGIS), `WORLDOS_REDIS_URL`,
`WORLDOS_EXECUTION_BACKEND` (`background` default | `celery`),
`WORLDOS_SEED_ON_STARTUP`, `POSTGRES_USER/PASSWORD/DB`,
`NEXT_PUBLIC_API_BASE_URL` (browser-visible backend origin).

### Ingesting data (first run)

Catalogue sources are seeded as *definitions only* — no observations exist
until you ingest. Find a source id via `GET /api/v1/data-sources` (match on
`geographic_coverage`, e.g. `India (IND)`), then:

```powershell
Invoke-RestMethod "http://localhost:8000/api/v1/data-sources/{id}/ingest" -Method Post
```

Ingestion is idempotent: re-runs skip already-recorded observations as
duplicates and never overwrite them. World Bank values land as `ESTIMATED`,
Ember electricity generation as `OBSERVED` — see
[`docs/datasets.md`](./docs/datasets.md) for licences and mappings.

## Try the reference experiment (§1.8 electricity-tax cut)

The spec's MVP experiment — *"What happens if the government reduces
fuel/electricity taxes?"* — runs end-to-end today:

1. Open **Simulation Lab → Alternative-reality scenarios**.
2. Create a scenario (e.g. `Electricity tax cut −20%`, region `IN`, 10 years).
3. Add intervention: variable `government_energy_tax_rate_percent`,
   type **Percent change**, value `-20`, from `2026`.
4. **Run scenario** — execution is asynchronous (202 + polling); a
   checkpoint reference like `{run_id}:completed-year-2035` appears on completion.
5. Compare: demand rises ~**+3.00% from 2027** (tax → price +1y → demand),
   emissions follow generation (+3y), with damped feedback loops reported.
   Download the JSON/CSV/Markdown research report from the same panel.

Equivalent API flow: `POST /scenarios` → `POST /scenarios/{id}/interventions`
→ `POST /scenarios/{id}/run` → poll `GET /scenarios/{id}/status` →
`GET /scenarios/{id}/compare`.

## Verify the build

```powershell
# Backend (from backend/)
.venv\Scripts\python -m pytest                       # 80 tests
# Simulation engines (from repo root, any Python with pytest)
python -m pytest simulation/tests                    # 29 tests
# Frontend (from frontend/)
npm test                                             # 9 tests
npm run typecheck
npm run lint
npm run build
# Compose wiring (no daemon needed)
docker compose config
```

Last full verification: backend 80 passed, simulation 29 passed, frontend
9 + typecheck/lint/build clean, Docker stack (incl. Celery profile) smoked.

## Project layout

```text
WorldOS/
├── WORLDOS.md               # The spec (6 concatenated docs + agent instructions)
├── AGENTS.md                # Agent instructions for this repo
├── README.md                # This file
├── docker-compose.yml       # postgis · timescaledb · redis · backend · worker(profile) · frontend
├── .env.example             # Environment template (never commit real .env)
├── frontend/                # Next.js 16 + React 19 + TS + Tailwind v4
│   ├── app/                 # Root layout (Inter/JetBrains Mono), globals (§4.3 palette)
│   ├── components/          # AppShell, WorldMap (MapLibre), Dashboard, Inspector, Search, charts…
│   ├── features/            # world-explorer · world-intelligence · entity-registry
│   │                        # simulation-lab · timeline · research (+ scenarios feature dir)
│   ├── hooks/ · services/ · stores/   # Zustand shell store (nav/selection)
│   └── lib/api.ts           # Typed API client for every backend area
├── backend/                 # FastAPI (Python 3.12)
│   ├── app/
│   │   ├── main.py          # App factory, CORS, request-ID, lifespan seeding
│   │   ├── api/             # health · world · entities · variables · data_sources
│   │   │                    # observations · analytics · models · dependencies
│   │   │                    # scenarios · validation
│   │   ├── core/            # Settings (pydantic), structured JSON logging
│   │   ├── db/              # Engine/session, declarative Base, seed.py (ontology+catalogue+models+deps)
│   │   ├── ingestion/       # Catalogue (§5.8) + World Bank/OWID connectors
│   │   ├── middleware/      # X-Request-ID propagation
│   │   ├── models/          # SQLAlchemy: ontology · registry · data · simulation
│   │   ├── repositories/    # Data-access layer per domain
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # Business logic: ingestion, analytics, models,
│   │   │                    # dependencies, scenarios/orchestration, validation
│   │   └── tasks/           # Celery app + scenario execution task
│   ├── migrations/          # Alembic (head: 6ca351e1fb77)
│   └── tests/               # pytest (health, ontology, registry, data, ingestion,
│                            # analytics, models, dependencies, scenarios, Phase 8/9/10)
├── simulation/              # Pure compute engines (stdlib only, no DB)
│   ├── core/                # DataPoint/ModelResult types, series alignment
│   ├── models/energy/       # demand.py · supply.py
│   ├── models/economy/      # impact.py · gdp.py
│   ├── models/environment/  # emissions.py
│   ├── models/population/   # projection.py
│   ├── dependencies/        # Graph engine: traversal, delays, damped feedback
│   ├── orchestrator/        # Scenario execution + uncertainty sweep
│   ├── validation/          # Metrics, grid-search calibration, sensitivity
│   └── tests/               # Pure-engine unit tests
├── data/                    # Pipeline docs (implementation lives in backend/app/ingestion)
├── infrastructure/          # Infra notes (Compose lives at repo root)
├── docs/
│   ├── architecture.md      # Per-phase architecture & decision record
│   └── datasets.md          # Dataset catalogue: licences, mappings, deferrals
├── scripts/ · tests/        # Cross-cutting helpers (placeholders by design)
└── WORLDOS.md §6.3          # Original proposed layout (this repo follows it,
                             # with docs/ kept as records instead of split copies)
```

## Architecture

```mermaid
flowchart TB
    UI[Next.js Frontend<br/>MapLibre globe · dashboards · lab]
    API[FastAPI backend · /api/v1<br/>routers → services → repositories]
    PG[(PostgreSQL + PostGIS<br/>registry · observations · runs)]
    TS[(TimescaleDB service<br/>provisioned; hypertable guarded)]
    RD[(Redis<br/>broker/cache)]
    WK[Celery worker<br/>optional profile]
    SIM[simulation/ pure engines<br/>models · graph · orchestrator]
    WB[World Bank API v2<br/>CC BY 4.0]
    OW[OWID Grapher / Ember CSV<br/>CC BY 4.0]
    ING[Ingestion connectors<br/>catalogue → normalized observations]

    UI -->|REST /api/v1, TanStack Query| API
    API --> PG
    API --> TS
    API --> RD
    API --> SIM
    WK --> SIM
    WK --> PG
    ING --> WB
    ING --> OW
    ING --> PG
```

Key boundaries (WORLDOS.md §2.1/§2.3): frontend, backend, data ingestion,
and simulation are independent components; **the frontend is never the
source of truth** for world data or results. Long simulations are async
jobs (in-process background tasks by default, Celery worker optionally),
never blocking HTTP requests. Scenario execution writes only
`simulation_runs`/`simulation_results` — baseline observations are immutable.

**Storage by purpose (§5.15):** PostgreSQL (structured registry), PostGIS
(`geom GEOMETRY(4326)` + GiST indexes; GeoJSON payloads retained),
TimescaleDB (provisioned; observations hypertable conversion is guarded in
the migration and activates only on a Timescale-backed DB), Redis
(broker/cache), Parquet/Zarr-ready via object storage later. Graph data
lives in Postgres tables until workload justifies Neo4j.

## Frontend guide

Globe-first cinematic workspace (frontend redesign): glass top bar
(brand · global search · current-world selector · settings) · collapsible
icon sidebar (labels + short descriptions; horizontal strip on mobile) ·
center workspace with page-enter motion · contextual right inspector ·
floating globe toolbar on Explore Earth. Design tokens live in
`frontend/app/globals.css` (deep-space palette mapped onto the existing
Tailwind token names, glass surfaces, reduced-motion support).

| Nav section | Screen | Backing data |
|---|---|---|
| World Home | KPI cards (live registry counts), 12 layer shortcuts, recent entities | `/world/overview`, `/world/regions`, `/entities` |
| Explore Earth | Lazy-loaded MapLibre globe (globe projection, sky treatment, idle rotation, OSM tiles), region selector with fly-to, layer filter with counts, entity list, cluster LOD, bottom toolbar (zoom/global/layer/markers) | `/world/layers`, `/entities/{id}`, `/observations`, `/world/regions` |
| Understand the World | Country selector (shared with Explorer/inspector), indicator cards with plain-language explainers (value/unit/status/source/date), SVG history charts, dataset catalogue | `/analytics/regions/{id}`, `.../series`, `/data-sources` |
| World Systems | 12 layers with icons + plain descriptions, entity types, core variables, registered entities | `/world/layers/{id}` |
| Simulation Studio | Model registry + backtests; dependency graph + impact estimator; guided scenario flow (1 create a world → 2 add a what-if change → 3 run & compare, with uncertainty band, explanations, exports) | `/models`, `/dependencies/graph`, `/analytics/dependency-impact`, `/scenarios/*` |
| World Timeline | Impact timeline events (intervention → first deviation → peak) per completed scenario | `/scenarios/{id}/timeline` |
| Research & Reliability | Model performance dashboard, backtest/calibrate/sensitivity/reproducibility actions, data-quality/performance/security reports | `/validation/*`, `/models/{id}/*` |
| Data Sources | Catalogue registry with licence + last-ingested freshness | `/data-sources` |
| Settings | Honest placeholder ("later phase") | — |

Right inspector (persistent): entity detail (type/layer/status/attributes/
recent observations with provenance) when an entity is selected; otherwise a
country panel for the selected region (top sourced indicators + navigation
suggestions), plus the backend-health panel below it. Global search queries
the entity registry by name. The top-bar world selector switches context
between the baseline world and any completed alternative scenario.

**Globe engine decision:** MapLibre GL (tokenless OSM basemap + built-in
GeoJSON clustering for §4.6 LOD). CesiumJS remains the named alternative in
§4.6 and can replace the viewer behind the same component props later.

## Backend API reference

Base path `/api/v1`. Full interactive docs at `/docs` (FastAPI/OpenAPI).

| Area | Endpoints |
|---|---|
| Health | `GET /health` |
| World | `GET /world/overview` · `GET /world/layers` (+`/{id}` detail) · `GET/POST /world/regions`, `GET /world/regions/{id}` (`?bbox=minlon,minlat,maxlon,maxlat`) |
| Entities | `GET /entities` (filters: type/country/status/`q`/bbox/pagination) · `GET/POST/PATCH /entities/{id}` · `GET /entities/{id}/relationships` |
| Variables | `GET /variables` (?layer_id) · `GET /variables/{id}` · `.../metadata` · `.../history` (real observations, chronological) |
| Data sources | `GET/POST/PATCH /data-sources` · `POST /data-sources/{id}/ingest` · `GET /data-sources/{id}/provenance` · ingestion-jobs (create/list/patch) · quality-reports (create/list) |
| Observations | `POST /observations` · `GET /observations` (variable/entity/region/source/status/time filters) · `GET /observations/{id}` — **no PATCH/DELETE by design** |
| Analytics | `GET /analytics/global` (global-region only) · `GET /analytics/regions/{id}` · `GET /analytics/regions/{id}/variables/{id}/series` · `POST /analytics/dependency-impact` |
| Models | `GET/POST /models` · `GET /models/{id}` · `GET/POST /models/{id}/versions` · `POST .../versions/{vid}/parameters` · `POST /models/{id}/validate` |
| Dependencies | `GET/POST/PATCH /dependencies` · `GET /dependencies/{id}` · `GET /dependencies/graph` |
| Scenarios | `POST/GET/PATCH /scenarios` · `POST/GET /scenarios/{id}/interventions` · `POST /scenarios/{id}/run` (202) · `GET .../status|results|compare|timeline|geo-impact|explanation` · `POST .../uncertainty|comparisons` · `GET .../export?format=json\|csv` · `GET .../report` |
| Validation | `POST /models/{id}/backtest|calibrate|sensitivity|reproducibility` · `GET /validation/data-quality|performance|security` |

Validation conventions: unknown references → 422, duplicate unique keys →
409, missing resources → 404, total connector failure → 502 (failed job
still recorded). Input bounds (coordinates, confidence 0..1, pagination
caps, delays ≥ 0) are enforced by schemas.

## Ontology & data integrity

- **12 world layers** (§1.6): Space/Orbital · Atmosphere · Oceans/Water ·
  Land/Geology · Biosphere · Population/Society · Buildings/Infrastructure ·
  Technology/Devices · Energy/Electricity · Manufacturing/Supply Chains ·
  Economy/Finance · Government/Geopolitics — seeded with **40 entity
  types** and **36 core variables** (units, types, home layers).
- **Regions:** `global` (Earth) roots `IN, US, CN, BR, DE, JP` national
  containers (more creatable via API, hierarchical by `parent_region_id`).
- **Data-status taxonomy (§5.13):** every world value is `OBSERVED`,
  `ESTIMATED`, `SIMULATED`, or `UNKNOWN` — shown in the UI as text + colour
  (never colour alone, §4.3).
- **Integrity rules (§5.16) enforced in code:** every observation has a
  value, unit, timestamp, and source; missing ≠ 0 (nulls are skipped and
  counted, never zero-filled); estimated stays distinct from observed;
  simulated results reference their run; models are versioned; scenarios
  reference baselines and never overwrite baseline observations;
  provenance (licence included) is preserved end-to-end.
- **Seeding discipline:** startup seeding writes *definitions only*
  (layers/types/variables/regions/catalogue/models/dependencies) — **no
  invented entities or statistics**. The entity registry starts empty.

## Datasets & licences

| Source | Licence (verified) | Coverage | Connector |
|---|---|---|---|
| World Bank WDI (`api.worldbank.org/v2`) | CC BY 4.0, attribution required | IN, US, CN, BR, DE, JP | JSON API → 8 indicators/variable mappings (pop, GDP→billion USD, inflation, unemployment, forest %, PM2.5, urban %, density) |
| Ember Yearly Electricity Data via OWID Grapher | CC BY 4.0 (Ember + OWID processing) | IN, US, CN | CSV → total generation TWh×1000→GWh |

Status mapping: World Bank = `ESTIMATED` (compiled estimates); Ember =
`OBSERVED` (compiled from official sources — rationale recorded per
observation metadata). Live state: **IN fully ingested** (WDI 302 obs +
Ember 41 obs), **US WDI ingested** (431 obs, 8 indicators); other catalogue
countries are one `POST /ingest` away.

**Deferred (documented, not faked):** CEA/fuel/weather/price/tax series
(no verified machine-readable licence yet), Ember electricity-CO₂ (no valid
Grapher slug found), total-CO₂/renewable-share WB indicators (**deleted
from the current API — verified live**), entity-level infrastructure
inventories. Full record: [`docs/datasets.md`](./docs/datasets.md).

## Models & simulation engine

Six registry models (v1, **uncalibrated** — parameters are versioned
assumptions; validation metrics are diagnostics, not validity claims):

| Model | Formulation (summary) | Output variables |
|---|---|---|
| `electricity_demand_model` | GDP/population elasticities around generation-proxied baseline + sector shares | demand, industrial, household GWh |
| `electricity_supply_model` | Base generation compounded at growth rate (+ adequacy vs demand) | generation GWh, ratio |
| `electricity_emissions_model` | generation × grid factor (700 tCO₂/GWh) | energy emissions MtCO₂e |
| `electricity_economic_impact_model` | price elasticity → demand; inverse-elasticity implied GDP | demand GWh, GDP |
| `population_projection_model` | Exponential trend (registered growth or recent-window CAGR) | population |
| `gdp_projection_model` | Exponential trend (registered growth or recent-window CAGR) | GDP |

**Dependency engine** (10 seeded links): percent-to-percent elasticity
propagation with accumulated time delays, linear superposition, and damped
feedback cycles (0.5 per revisit, depth-bounded), cycles always reported.
**Orchestrator** (single-pass, documented in-module): baselines from
Phase 5 models → interventions from their effective year → graph
propagation → emissions identity recomputed last. **Uncertainty**:
deterministic ±20% parameter sweeps (bands, not confidence intervals).

## Validation & reliability (Phase 9)

- **Backtest**: holdout evaluation (base year = holdout start). Demand model
  live: in-sample MAPE 17.84% (n=41) vs **holdout MAPE 6.66%** (n=10).
- **Calibrate**: coordinate grid search minting new versions — live demand
  calibration `1.0.0-cal1` (MAPE 17.84% → 13.25% in-sample; holdout check
  required before trusting).
- **Sensitivity / reproducibility**: ±20% tornado tables; double-run
  bit-equality + input hash.
- **Reports**: data-quality (11 checks), performance smoke timings
  (medians vs thresholds), security posture (currently **FAIL**: no auth).

## Delivery history — all changes, phase by phase

- **TASK 01 (foundation):** prerequisites installed (Git/Python/Docker via
  winget); §6.3 repo layout; Next.js 16 frontend shell (§4.5 layout, §4.3
  palette, Inter/JetBrains Mono); FastAPI backend with `/api/v1/health`,
  JSON logging, request-ID middleware, CORS; Docker Compose (PostGIS,
  TimescaleDB, Redis, both apps); Alembic wired; pytest + Vitest; git init.
- **TASK 02 (ontology):** `world_layers/entity_types/physical_variables/
  geographic_regions/world_entities/dependency_edges` models + migration;
  12-layer/40-type/36-variable seed (definitions only); registry APIs
  (layers, regions, entities CRUD, relationships, variables); data-status
  enum; idempotent startup seeding.
- **Phase 2 (data foundation):** `data_sources/ingestion_jobs/
  data_quality_reports/observations/observation_metadata` models; provenance-
  enforcing observation APIs (immutable); PostGIS `geom` columns + GiST
  indexes + GeoJSON backfill; bbox filtering (`ST_Intersects` on Postgres,
  GeoJSON fallback on SQLite); guarded TimescaleDB hypertable conversion;
  custom dialect type to keep SQLite tests SpatiaLite-free.
- **Phase 3 (frontend):** MapLibre globe Explorer (clustering LOD), dashboard
  with live registry counts, Systems browser, global search, entity
  inspector, data-sources panel; entity responses enriched with type/layer.
- **Phase 4 (intelligence):** licence-verified catalogue (WB WDI + Ember);
  connectors with unit conversions and missing-value skipping; ingestion
  service (jobs, dedupe, auto quality reports); analytics endpoints;
  World Intelligence screen (cards, regional filter, SVG history charts).
  Two WB indicators found deleted on the live API and deliberately unmapped.
- **Phase 5 (models):** model registry tables/APIs; pure compute models for
  demand/supply/emissions/economic impact in `simulation/`; validation
  service persisting runs/results as SIMULATED; Simulation Lab backtest UI;
  backend Docker image switched to repo-root context to ship `simulation/`.
- **Phase 6 (dependencies):** `dependencies` registry (10 seeded links with
  rules/elasticities/delays/evidence/status); pure graph engine (traversal,
  cycles, damped feedback); `POST /analytics/dependency-impact`; SVG graph
  visualization + impact estimator in the Lab.
- **Phase 7 (alternative reality):** scenarios/interventions/comparisons
  tables + FK wiring; pure orchestrator (baselines → interventions → graph
  propagation → emissions identity); async runs (202 + BackgroundTasks)
  with phase checkpoints and reproducibility hashes; results/compare APIs;
  scenario manager UI. §1.8 tax experiment verified live end-to-end.
- **Phase 8 (results/analytics):** stored comparisons; impact timeline
  (API + screen); geographic impact (single-region honesty); dependency-
  chain explanations; ±20% uncertainty sweep bands on charts; JSON/CSV/
  Markdown exports and research reports with download buttons.
- **Phase 9 (validation/reliability):** holdout backtesting; grid-search
  calibration minting new model versions; sensitivity tables;
  reproducibility checks; data-quality (11 checks), performance (smoke
  timings), and security (honest FAIL on missing auth) reports; Research
  Center UI (performance dashboard + actions + report panels).
- **Phase 10 (global expansion):** 5 new national regions; catalogue
  generalized to 6 WDI countries + 3 Ember countries (unique constraint
  migration); urban/density WB mappings; population + GDP trend models;
  optional Celery worker (compose profile) sharing the one execution code
  path; US live ingestion (431 obs) and a distributed Celery scenario run
  verified. Deferred items (entity inventories, CEA, Ember CO₂) documented
  with reasons in `docs/datasets.md`.
- **Frontend redesign (post-Phase 10):** complete UI overhaul with zero
  backend/API changes — new cinematic design tokens in `globals.css`
  (mapped onto existing Tailwind names), collapsible plain-language
  navigation (World Home/Explore Earth/Understand the World/World Systems/
  Simulation Studio/World Timeline/Research & Reliability/Data Sources/
  Settings) with icons, glass top bar with a functional current-world
  selector, contextual inspector with a country panel, lazy-loaded globe
  with sky/background treatment, idle rotation (reduced-motion aware) and a
  floating bottom toolbar (zoom/global view/layer/markers), region
  navigation shared across Explorer/Intelligence/inspector, layer icons +
  plain descriptions, per-indicator explainers, guided 3-step Simulation
  Studio flow, page-enter motion, responsive stacking (mobile nav strip +
  bottom inspector), visible focus states, and reduced-motion support.
  All previous screens/capabilities preserved under the new labels;
  frontend tests/typecheck/lint/build and Docker smoke re-verified.

## Security warning & known limitations

- **No authentication/authorization/rate-limiting exists.** The security
  report (`GET /validation/security`) FAILs on this by design. Do not expose
  beyond trusted local networks; rotate the `.env.example` development
  database password before any shared deployment.
- **Parameters are uncalibrated v1 assumptions.** Backtest MAPEs are
  diagnostics; calibration is in-sample. Do not present outputs as
  validated forecasts. Every simulated value is labelled `SIMULATED` with
  its assumptions attached.
- **Orchestrator is single-pass** (models → interventions → graph →
  emissions identity), not a coupled solver; scenario execution is
  single-region (India/US/etc. baselines exist, but scenarios run per-region).
- **Data coverage is a vertical slice:** live observations cover IN (full)
  and US (WDI) for layers 02/05/06/09/11; other layers/countries are
  defined-but-unpopulated until their connectors ingest. Fuel, weather,
  prices, taxes/subsidies, and observed emissions series are deferred
  (see `docs/datasets.md`).
- **TimescaleDB hypertable** conversion is guarded in the migration: it
  activates only on a Timescale-backed database; the primary PostGIS DB
  warns and skips. Observations currently live in the primary DB.
- **Geometry:** PostGIS `geom` on Postgres; JSON fallback on SQLite
  (tests). Map tiles require internet (OpenStreetMap); no Cesium/Ion token
  is needed with the current MapLibre setup.
- **Execution:** default in-process background tasks; Celery mode needs the
  `celery` compose profile + Redis. Checkpoints are persisted phase
  markers, not resumable worker snapshots.

## Documentation index

| Document | Contents |
|---|---|
| [`WORLDOS.md`](./WORLDOS.md) | The full spec — §1 PRD · §2 TRD/stack/API · §3 app flow/screens · §4 UI/UX · §5 schema · §6 implementation plan · §7 master agent instructions |
| [`AGENTS.md`](./AGENTS.md) | Compact agent instructions: verified commands, boundaries, integrity rules, current state |
| [`docs/architecture.md`](./docs/architecture.md) | Per-phase architecture & decision record (stack, deviations, limitations) |
| [`docs/datasets.md`](./docs/datasets.md) | Dataset catalogue: licences (verified 2026-12-16), indicator mappings/conversions, deferred candidates with reasons |
| [`frontend/AGENTS.md`](./frontend/AGENTS.md) | Generated warning: this Next.js version differs from older training data — read `frontend/node_modules/next/dist/docs/` before framework-level changes |
| [`backend/README.md`](./backend/README.md) · [`frontend/README.md`](./frontend/README.md) | Package-level run/verify notes |

**Development philosophy:** incremental, verified delivery — each phase was
implemented, unit/integration tested, migration-cycled, and smoke-tested on
the Docker stack (PostGIS) before moving on. Prefer executable sources of
truth (migrations, schemas, tests) over prose when they disagree.

---

*WORLDOS — a global digital twin and interactive alternative-reality
simulation engine. Model what can be measured, estimate what can be
inferred, simulate what can be explained, connect what can be validated,
identify what remains unknown.*
