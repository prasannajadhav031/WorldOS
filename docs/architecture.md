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

## Phase 5 — Initial Domain Simulation (delivered)

Per §6.2 Phase 5 (Energy + Economy + Environment vertical slice):

- **Model registry** (§5.10, migration `752c1be8088e`): `simulation_models`,
  `model_versions`, `model_parameters` seeded with four v1 models —
  electricity demand (GDP/population elasticities + sector shares),
  electricity supply (growth compounding + adequacy), electricity
  emissions (grid factor), economic impact (price elasticity chain).
  Registry APIs: `GET/POST /models`, versions, parameters (409 on
  duplicate code/version/parameter).
- **Compute models** live in the top-level `simulation/` package (§6.3) as
  pure stdlib functions over annual series with explicit assumptions on
  every result; backend image now builds from the repo-root context so the
  package ships with the API (`simulation` import shim in
  `backend/app/services/model_service.py`, parents[3] = repo root locally,
  `/app` in the image).
- **Validation execution** (`POST /models/{id}/validate`): backtests each
  model against ingested India observations (demand vs observed generation
  as baseline proxy; supply trend vs generation; impact inverted vs GDP;
  emissions has no observed comparator yet → metrics null + warning).
  Runs/results persist per §5.11 labelled `SIMULATED` with reproducibility
  hashes, per-result validation metrics in uncertainty metadata, and the
  version's `validation_metrics` updated. `scenario_id` stays null until
  Phase 7 adds the scenarios table/FK.
- **Frontend**: Simulation Lab shows the registry (formulation,
  parameters, assumptions, limitations) and runs/displays backtests
  (metrics, observed-vs-modeled chart, comparison table) with an explicit
  "diagnostic, not a forecast" banner. Scenario creation remains Phase 7.
- **Live check:** demand backtest over 41 overlapping years → MAPE 17.84%,
  bias −4.80% — reported as-is for uncalibrated elasticities; calibration
  is Phase 9 work, parameters are versioned to make that auditable.

## Phase 6 — Dependency Engine (delivered)

Per §6.2 Phase 6 (schema §5.9):

- **Registry** (migration `b94676885465`): `dependencies` table seeded with
  10 cross-system links (GDP/population→demand, demand→sector splits,
  demand→generation lag, generation→emissions/gdp/price, price→demand,
  tax→price), each with mathematical rule, elasticity in
  `parameter_definition`, delay, confidence, evidence reference, model
  link, and `validation_status` (`structural` for the emissions identity,
  `assumed_v1` elsewhere — honest until Phase 9 calibration). APIs:
  `GET/POST/PATCH /dependencies`, `GET /dependencies/graph`.
  Constraints: references must resolve (422), no self-loops, non-negative
  delays, confidence 0..1, duplicate triples 409.
- **Engine** (`simulation/dependencies/engine.py`, pure + unit-tested):
  adjacency graph, bounded DFS cycle enumeration, and percent-to-percent
  propagation — delays accumulate along paths, multiple paths superpose
  linearly, feedback-loop revisits are damped (0.5^revisits, depth-bounded)
  and cycles are reported rather than hidden. Assumptions are returned
  with every result.
- **Impact analytics**: `POST /analytics/dependency-impact` executes the
  engine over registry rows (by variable code/id + region scope check).
  Live check: tax −20% → price −10% (+1y) → demand +3% → emissions +3%
  (+3y), with two damped feedback cycles reported.
- **Visualization**: Simulation Lab dependency panel — layered SVG graph
  (sign/delay/elasticity on edges, click-to-select node) + impact
  estimator form with per-path results table and cycle reporting.
- **Not yet**: `dependency_edges` (entity-level) population and the
  Phase 7 orchestrator's use of this engine for scenario execution;
  constraint checking beyond registry-level rules arrives with execution
  (Phase 7) and calibration (Phase 9).

## Phase 7 — Alternative Reality Engine (delivered)

Per §6.2 Phase 7 (schema §5.11, migration `d0834b172058`):

- **Scenarios/interventions**: `scenarios` + `scenario_interventions`
  tables and full §2.6 APIs (create/list/get/patch, add/list interventions).
  Validation: region must exist, variable/entity/region references resolve,
  percent/set interventions require their value field, edits blocked while
  running (409); editing after completion resets status to draft.
  `baseline_reference` records the chosen baseline (region + basis);
  `workspace_id`/`created_by` stay null until auth/workspaces land.
- **Orchestrator** (`simulation/orchestrator/engine.py`, pure + tested):
  Phase 5 models build baseline trajectories (drivers extrapolated by
  recent CAGR beyond observations), interventions shift trajectories from
  their effective year, the Phase 6 graph propagates deltas with delays
  and damped feedback, and the emissions identity is recomputed last.
  Single-pass composition is documented in-module; no coupled solver is
  claimed.
- **Async execution**: `POST /scenarios/{id}/run` → 202 + queued run;
  BackgroundTasks execute with their own session, updating checkpoint
  references per phase (`baseline` → `interventions-applied` →
  `results-written:N` → `completed-year:Y`), reproducibility hash over
  inputs/params/interventions/dependencies, and scenario/run status
  transitions. Failures persist failed runs with errors (no baseline writes).
- **Results/compare**: `GET .../results` (latest completed run or by id),
  `GET .../compare` diffs simulated vs no-intervention baseline (or another
  scenario's latest run) per variable/year. `scenario_comparisons` table
  exists; GET compare computes on the fly without persisting (Phase 8).
- **Frontend**: Scenarios panel in the Simulation Lab (create, intervene,
  run/poll status with checkpoint display, modeled-vs-baseline chart and
  diff table). Live check of the §1.8 experiment: tax −20% from 2026 →
  demand +3.00% from 2027 (growing with feedback), checkpoint
  `completed-year-2035` on a 10-year horizon.

## Phase 8 — Results and Analytics (delivered)

Per §6.2 Phase 8:

- **Comparison engine**: Phase 7 on-the-fly compare plus *stored*
  comparisons (`POST/GET /scenarios/{id}/comparisons` over the §5.11
  `scenario_comparisons` table; metadata carries per-variable peaks).
  GET compare remains compute-on-read for baseline-trajectory comparisons.
- **Impact timeline** (`GET /scenarios/{id}/timeline` + Timeline screen):
  intervention, first-deviation, peak-deviation (negligible ±0.01% peaks
  filtered), and run-completed events per variable.
- **Geographic impact** (`GET .../geo-impact`): single-region honesty —
  scenario region + impacted variables with peaks; all other regions listed
  as *not simulated*, never shown as impacted.
- **Dependency-chain explanations** (`GET .../explanation?variable_code=`):
  deterministic re-execution producing per-chain natural-language paths
  with effects/arrivals, assumptions, and warnings.
- **Uncertainty representation**: deterministic ±20% one-at-a-time
  parameter sweep over the registry parameters (11 runs incl. base),
  returned as per-year min/median/max bands and drawn as a shaded band on
  the results chart. Explicitly **not** a confidence interval (sensitivity
  of an uncalibrated v1 model structure).
- **Exports/research reports**: JSON + CSV export of scenario/results/
  compare, and a Markdown research report (interventions, assumptions,
  key impacts, catalogue provenance with licences, uncertainty note) via
  `GET .../export` and `GET .../report`; UI download buttons in the lab.
- Live verification on the Phase 7 tax scenario: 14 timeline events,
  6 impacted variables, 3 explanation chains for demand, 11-year
  uncertainty band (11 sweep runs), report/CSV downloads served correctly.

## Phase 9 — Validation and Reliability (delivered)

Per §6.2 Phase 9:

- **Historical backtesting**: `POST /models/{id}/backtest` — genuine
  holdout (base year = holdout start; later years are driver-conditioned
  projections vs observed outcomes) alongside in-sample fit, persisted as
  `kind=backtest` runs and merged into version validation metrics.
  Live demand model: in-sample MAPE 17.84% (n=41) vs holdout MAPE 6.66%
  (n=10, bias +6.66% — systematic overprediction, reported as-is).
- **Calibration**: coordinate grid search (`simulation/validation/`)
  minimizing in-sample MAPE; mints a **new model version** with calibrated
  parameters + calibration metadata (prior version untouched). Live demand
  calibration: MAPE 17.84% → 13.25% (gdp_elasticity 0.8→0.72,
  population_elasticity 0.5→0.625). Emissions calibration refuses (422) —
  no observed comparator exists to calibrate against.
- **Sensitivity analysis**: `POST /models/{id}/sensitivity` — ±20%
  one-at-a-time tornado table at the horizon year.
- **Reproducibility**: `POST /models/{id}/reproducibility` — double-run
  bit-equality check + canonical input hash.
- **Reliability reports** (`GET /validation/*` + Research Center):
  data-quality (11 checks: duplicates, future-dated, unobserved variables,
  stale/never-ingested sources, coordinate coverage, uncalibrated
  versions/dependencies — live: 7 pass / 4 warn), performance smoke timings
  (median-of-5 vs §2.7-style thresholds — live: 2.6–12 ms, pass; medians,
  not p95), and security posture (**FAIL overall**: authentication/RBAC
  and rate limiting are not implemented — surfaced honestly with a
  remediation recommendation; observation immutability and input
  validation pass).
- **Research Center UI**: model performance dashboard (latest fit evidence
  per model), backtest/calibrate/sensitivity/reproducibility actions with
  results, and the three reliability report panels.

## Phase 10 — Global Expansion (delivered)

Per §6.2 Phase 10, within licence-verified bounds (see `docs/datasets.md`):

- **Geographic expansion**: national regions US/CN/BR/DE/JP seeded as
  containers; the World Bank catalogue generalized to 6 countries and
  Ember electricity generation to US/CN (9 catalogue entries total).
  Per-country ingestion is connector-identical (country parameter), with
  the `data_sources` unique constraint widened to
  (provider, dataset, geographic_coverage) — migration `6ca351e1fb77`
  (batch mode on SQLite). Live check: US WDI ingestion = 431 observations,
  8 indicators incl. new urban-share and population-density mappings.
- **Additional domain models**: population trend projection and GDP trend
  projection (`simulation/models/population|economy`), registry-seeded,
  dispatch-wired, calibratable (growth_rate), with holdout-leakage
  warnings when growth is series-derived. The orchestrator baseline is
  unchanged (these are standalone registry models like supply).
- **Distributed computation**: optional Celery execution path —
  `WORLDOS_EXECUTION_BACKEND=celery` + compose profile `celery` (worker
  service, Redis broker) executing the same tested code path as the
  in-process background mode via one shared own-session executor.
  Live-verified: worker received and completed a tax-cut scenario run
  (checkpoint `completed-year-2030`). Default remains `background`.
- **Not expanded (documented, not faked)**: entity-level infrastructure
  inventories (no verified open entity dataset integrated — registry CRUD
  is ready), Ember electricity-CO₂ (no verified Grapher slug found),
  CEA/fuel/weather/price/tax series (licence/machine-access unverified),
  and layers 01/03/04/07/08/10/12 remain defined-but-unpopulated.

All ten implementation phases of WORLDOS.md §6.2 are now delivered at
least at foundation/vertical-slice level. The standing gaps are the
honest ones: no authentication/RBAC/rate-limiting (security report FAIL),
uncalibrated v1 parameters, single-region scenario execution, and the
deferred datasets above.

## Frontend redesign (post-Phase 10, no backend changes)

A complete UI redesign preserving every API integration and capability:

- **Design system**: new palette (`#050A12` base, `#0A1220` chrome,
  `#111D2D` panels, `#54C8FF/#398BFF` accents, `rgba(160,190,220,0.13)`
  borders, glass surfaces) mapped onto the existing Tailwind token names in
  `frontend/app/globals.css` — all screens restyled with zero component
  token churn; status colours retained. Page-enter motion, slim scrollbars,
  visible `:focus-visible` rings, and a global `prefers-reduced-motion`
  kill-switch were added.
- **Navigation mapping**: Overview→World Home, World Explorer→Explore
  Earth, World Intelligence→Understand the World, Systems→World Systems,
  Simulation Lab+Scenarios→Simulation Studio, Timeline→World Timeline,
  Research→Research & Reliability. Collapsible desktop sidebar (icons +
  descriptions), horizontal strip on mobile, glass top bar with global
  search and a **functional current-world selector** (baseline vs completed
  scenarios from the API).
- **Inspector**: contextual — entity detail when selected, otherwise a
  country panel for the shared selected region (top indicators with
  status/source) + navigation suggestions. Region selection now lives in
  the zustand store and stays in sync across Explorer, Intelligence, and
  the inspector.
- **Earth experience**: lazy-loaded (`next/dynamic`, ssr off) MapLibre
  globe with sky/background treatment, attribution preserved, idle
  auto-rotation (paused on interaction, disabled under reduced motion),
  region fly-to (geometry point or seeded-country viewpoints), and a
  floating bottom toolbar (zoom ±, global view, layer select, marker
  visibility) wired to the live map instance. Cesium remains deferred
  (no demonstrated need; MapLibre clustering satisfies §4.6 LOD).
- **Screens**: plain-language headings/copy throughout; Systems gained
  per-layer glyphs + descriptions; Intelligence gained per-indicator
  explainers; Simulation Studio gained a guided 3-step scenario flow
  (create → intervene → run & compare) with running-state pulse.
  Settings remains the only placeholder screen.
- Verified: frontend tests/typecheck/lint/build, backend 81 + simulation
  29 tests (unchanged code), Docker frontend rebuilt and smoked
  (200 with new nav labels). Not verified in a real browser: WebGL
  interaction details and device emulation (no browser harness in this
  environment) — responsive behaviour is implemented via Tailwind
  breakpoints and reduced-motion CSS, exercised only at build/smoke level.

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
