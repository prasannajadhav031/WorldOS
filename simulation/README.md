# WORLDOS Simulation Engine

Placeholder package skeleton from TASK 01 (WORLDOS.md §6.3). Domain models
arrive in Phase 5 (Energy + Economy + Environment vertical slice, §1.8/§6.2),
the dependency engine in Phase 6, and the alternative-reality orchestrator in
Phase 7. Nothing here is implemented yet — do not wire UI to it.

Planned layout: `core/` (clock, state), `orchestrator/` (job coordination,
checkpoints, reproducibility), `interfaces/` (model input/output contracts),
`models/{energy,economy,environment,infrastructure,population}/`,
`dependencies/`, `scenarios/`, `validation/`, `tests/`.
