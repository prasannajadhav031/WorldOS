# WORLDOS Infrastructure

Local development runs from the repo-root `docker-compose.yml` (TASK 01):
PostGIS, TimescaleDB, Redis, backend, frontend. This directory holds
supporting material split by concern (`docker/`, `database/`, `monitoring/`,
`deployment/`) as those areas grow; production provider selection is deferred
per WORLDOS.md §2.2 (based on workload, pricing, data residency, operations).
