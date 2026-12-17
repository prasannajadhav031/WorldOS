# WORLDOS — Agent Instructions

## Source of truth & current state

- **`WORLDOS.md` (v1.0, 2,190 lines) is the spec** — six concatenated documents: PRD (§1), TRD (§2), App Flow (§3), UI/UX Brief (§4), Backend Schema (§5), Implementation Plan (§6), plus Master Agent Instructions (§7). Read the relevant section(s) before implementing; don't work from memory of this summary.
- **All phases delivered**: TASK 01 + TASK 02 + Phases 2–10 built and verified (see `docs/architecture.md`, datasets in `docs/datasets.md`). Next.js frontend (dashboard/Explorer/Intelligence/Simulation Lab/Timeline/Research), FastAPI backend (Alembic head `6ca351e1fb77`), pure engines in top-level `simulation/` (6 registered models incl. population/GDP trends), multi-country catalogue (WDI×6 countries, Ember×3), optional Celery worker (`--profile celery`, `WORLDOS_EXECUTION_BACKEND=celery`; default in-process background). The frontend was then redesigned (cinematic globe-first UI, plain-language nav labels — World Home/Explore Earth/Understand the World/World Systems/Simulation Studio/World Timeline/Research & Reliability — collapsible sidebar, world selector, country inspector, lazy MapLibre globe with idle rotation + bottom toolbar; design tokens in `frontend/app/globals.css`, region selection shared via `stores/shell-store.ts`). There is no Phase 11 in the spec — future work is hardening: **authentication/RBAC/rate-limiting (security report FAIL — do not expose beyond trusted networks)**, calibration, deferred datasets (CEA etc.), and remaining-layer data. See `docs/architecture.md` known limitations.
- Docker daemon is running (WSL2 + Docker Desktop on this Windows 10 Home machine); `docker compose up --build` works and the backend container runs `alembic upgrade head` on boot.
- Source-of-truth hierarchy (§7.4): approved requirements → technical architecture → DB/API contracts → tested implementation → approved proposals. Never silently change product scope; flag ambiguities and get the engineering assumption approved before significant architectural decisions (§7.3).
- Stack/structure in the spec are **proposals, not settled fact**: §2.2 is a "recommended initial implementation stack", §6.3 repo layout "may evolve". Deviate only with architectural justification — never add tech unnecessarily (§7.2.19). TASK 01 deviations are recorded in `docs/architecture.md`.

## Verified commands (this machine, 2026-12-16)

Toolchain: Node 26.15 / npm 11 / Python 3.12.10 / Docker 29 (daemon up). After installs, a pre-existing shell may need `$env:Path` refreshed from the Machine+User registry values before `git`/`py`/`docker` resolve.

- Backend: `cd backend` → `py -3.12 -m venv .venv` → `.venv\Scripts\python -m pip install -r requirements-dev.txt` → `.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000`; single test: `.venv\Scripts\python -m pytest tests/test_health.py -q`; migrations: `.venv\Scripts\python -m alembic upgrade head` (`DATABASE_URL` env or settings; native default SQLite, Compose overrides to PostGIS).
- Frontend: `cd frontend` → `npm install` → `npm run dev` (port 3000), `npm test` (Vitest), `npm run typecheck`, `npm run lint`, `npm run build`. **`frontend/AGENTS.md` warns Next 16.5 differs from training data — read `frontend/node_modules/next/dist/docs/` before framework-level changes.**
- Docker: `docker compose up --build` (backend auto-migrates + seeds on boot; PostGIS :5432, TimescaleDB :5433) / `docker compose down`.
- TASK 02 verification order: backend pytest (18 tests incl. ontology/registry on isolated SQLite) → Alembic upgrade/downgrade/upgrade cycle → `docker compose up --build` with `/world/overview` returning live seeded counts on PostGIS. Phase 2: 35 pytest tests → SQLite migration cycle → Docker stack (data-source + observation + history + provenance + PostGIS bbox round-trip).

## Proposed stack (verify before scaffolding — §2.2)

- **Frontend:** React + TypeScript + Next.js + Tailwind, CesiumJS (or equiv. geospatial engine; also Three.js/MapLibre/Deck.gl), Zustand, TanStack Query. (Globe libraries are installed in Phase 3, not TASK 01.)
- **Backend:** Python + FastAPI + Pydantic + SQLAlchemy; NumPy/Pandas/Polars/SciPy/Xarray.
- **Data:** PostgreSQL + PostGIS (geospatial) + TimescaleDB (time-series); Parquet/Zarr analytics; S3-compatible object storage. Graph stays in Postgres tables initially — Neo4j only when workload justifies it.
- **Simulation:** Mesa, SimPy, NetworkX, SciPy, PyTorch/scikit-learn (as appropriate), MLflow for model tracking.
- **Infra (local dev):** Docker Compose, Redis + Celery (or equiv.) for async jobs, structured logging, monitoring. API base path `/api/v1`, REST first.

## Architecture boundaries (easy to get wrong)

- Frontend, backend, data ingestion, and simulation are **independent components**; the frontend is **never** the source of truth for world data or simulation results (§2.1). Keep `frontend/`, `backend/`, `data/`, `simulation/` separated (§6.3).
- **Long simulations are async jobs with progress reporting**, never blocking HTTP requests (§2.6). Targets (not guarantees — benchmark): cached API reads p95 < 500 ms, scenario creation < 1 s, 60 FPS ordinary scenes (§2.7).
- Geospatial rendering must use spatial indexing, clustering, level-of-detail, tiling, and viewport-based loading — **never render every global entity at once** (§4.6).

## Scope discipline — build in this order

- **Do not build all 12 layers or the whole app at once** (§7.2.20, §7.5). Follow Phases 0–10 (§6.2): foundation → world ontology → backend/data → frontend → intelligence → initial domain sim → dependency engine → alternative-reality engine → analytics → validation → global expansion.
- **All spec phases (0–10) are delivered** at foundation/vertical-slice level — see `docs/architecture.md` Phase 10 section for what expansion did and did not include (entity-level inventories and several layers' data remain deferred, documented). Calibration is in-sample grid search minting new versions (holdout backtest required before trusting); uncertainty bands are ±20% sensitivity sweeps, NOT confidence intervals. **No authentication exists yet** (security report FAIL) — do not expose beyond a trusted network. Orchestrator is single-pass (models → interventions → graph → emissions identity). Globe engine is MapLibre GL for now (CesiumJS deferred). Observations are immutable (no PATCH/DELETE); scenario runs never mutate baseline observations.
- **MVP is one vertical slice:** Energy + Economy + Environment, one country (India proposed, *subject to dataset availability/licensing* — no dataset is approved yet), variables = electricity generation/demand, fuel supply, power infrastructure, weather, industrial + household consumption, prices, govt taxes/subsidies, emissions. Reference experiment: *what if govt reduces fuel/electricity taxes?* (§1.8).

## Non-negotiable integrity rules

- **Never fabricate data**: no invented global statistics, no estimates presented as observations, no AI explanations presented as validated results, no fake sim UI that only changes displayed numbers (§7.2.6–9, 18; §3.6). Missing data is an explicit empty/error state — **missing ≠ zero** (§5.16.11).
- Every value shown must carry its status — **OBSERVED / ESTIMATED / SIMULATED / UNKNOWN** — plus unit, date/timestamp, geographic coverage, and source; colour must not be the only status indicator (§4.7, §4.10, §5.13).
- Every observation needs timestamp, unit, source, quality flag, geo+temporal resolution, and licence info; uncertainty is metadata (ranges/distributions), **not** a single confidence score (§5.7–5.8, §5.16).
- **Scenarios are isolated**: a scenario references a baseline, never overwrites baseline observations; interventions are explicit records; models are versioned, runs carry a reproducibility hash/checkpoints (§5.11, §2.5).
- Every dependency needs a documented causal/behavioural rule, time delay, geographic scope, confidence, evidence reference, and validation status (§1.5/5.9).
- Security is a requirement, not polish: auth + RBAC, input validation, rate limiting, secrets management, audit logging, licence enforcement, protection against malicious imports (§2.8).

## UI/UX anchors (§4 — easy to miss, don't improvise)

- Style: **Scientific Intelligence Interface + Geospatial Command Center** — not a generic admin/social dashboard. **Desktop layout:** left sidebar (nav/layers/scenarios) · center globe · right inspector (entity/variables/sources/dependencies) · top bar · bottom timeline. Complex sim config is desktop-first; mobile = overview/inspect/monitor only.
- Palette: Deep Space `#080D16`, Midnight Navy `#101A2B`, Panel `#162235`, Elevated `#1D2C40`, Scientific Blue `#4C9AFF`, Electric Cyan `#38D9E6`, World Green `#48C78E`, Warning Amber `#E9B44C`, Critical Red `#E76F72`, Text `#F1F5F9` / secondary `#98A9BC`, Border `#29394D`.
- Type: Inter (UI), Inter SemiBold headings, JetBrains Mono for technical values/coords/IDs. Charts: line=temporal, bar=comparison, heatmap=spatial intensity, network=dependencies, choropleth=geo indicators, Sankey=flows, uncertainty bands where supported; always units + time ranges (§4.9).

## Working method & definition of done (§7.3, §6.6)

- Before each major feature: read the relevant spec section → inspect the repo → identify dependencies → plan → define data contracts → name affected modules → implement → test → run tests → document. No unrelated changes; don't rewrite working modules unnecessarily.
- A feature is **done only if**: requirements met · conventions followed · contracts defined · unit tests pass (+ integration where applicable) · error/empty states handled · security met · docs updated · no fabricated data shown as real · works in the integrated app. **Never claim an unimplemented feature is complete.**
