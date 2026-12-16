# WORLDOS Simulation Engine

Phase 5 delivered the Energy/Economy/Environment compute models
(`models/energy`, `models/economy`, `models/environment`); Phase 6 delivered
the dependency graph engine (`dependencies/engine.py`: traversal with time
delays and damped feedback); Phase 7 delivered the orchestrator
(`orchestrator/engine.py`: baseline trajectories → interventions → graph
propagation → emissions identity), executed by the backend scenario service.

Planned layout: `core/` (clock, state), `orchestrator/` (job coordination,
checkpoints, reproducibility), `interfaces/` (model input/output contracts),
`models/{energy,economy,environment,infrastructure,population}/`,
`dependencies/`, `scenarios/`, `validation/`, `tests/`.
