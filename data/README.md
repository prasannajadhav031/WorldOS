# WORLDOS Data Pipeline

Phase 4 delivered the dataset catalogue, connectors, and ingestion service
in the backend (`backend/app/ingestion/`, `backend/app/services/ingestion_service.py`);
the licence-verified catalogue and mappings are recorded in
[`../docs/datasets.md`](../docs/datasets.md). Ingestion runs via
`POST /data-sources/{id}/ingest` (see root `README.md`). The `ingestion/`,
`normalization/`, `validation/`, `catalog/`, and `schemas/` directories
remain the home for pipeline extensions as further stages (e.g. CEA
connectors, normalization rules) are built per phase.
