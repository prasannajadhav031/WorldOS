import uuid


def _unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _create_source(api_client, **overrides):
    payload = {
        "provider_name": _unique("TASK02 Provider"),
        "dataset_name": _unique("task02-dataset"),
        "licence": "CC-BY-4.0 (test fixture)",
        "format": "csv",
        "geographic_coverage": "IN",
    }
    payload.update(overrides)
    return api_client.post("/api/v1/data-sources", json=payload)


def test_create_and_get_data_source(api_client):
    created = _create_source(api_client)

    assert created.status_code == 201
    body = created.json()
    assert body["licence"] == "CC-BY-4.0 (test fixture)"
    assert body["last_ingested_at"] is None

    fetched = api_client.get(f"/api/v1/data-sources/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["dataset_name"] == body["dataset_name"]


def test_duplicate_provider_dataset_conflict(api_client):
    first = _create_source(api_client).json()

    duplicate = _create_source(
        api_client,
        provider_name=first["provider_name"],
        dataset_name=first["dataset_name"],
    )
    assert duplicate.status_code == 409


def test_list_data_sources_search_and_unknown_404(api_client):
    created = _create_source(api_client).json()

    results = api_client.get(
        "/api/v1/data-sources", params={"q": created["provider_name"]}
    ).json()
    assert [s["id"] for s in results] == [created["id"]]
    assert api_client.get(f"/api/v1/data-sources/{uuid.uuid4()}").status_code == 404


def test_patch_data_source_updates_licence(api_client):
    created = _create_source(api_client).json()

    patched = api_client.patch(
        f"/api/v1/data-sources/{created['id']}",
        json={"licence": "ODbL-1.0 (test fixture)"},
    )
    assert patched.status_code == 200
    assert patched.json()["licence"] == "ODbL-1.0 (test fixture)"


def test_ingestion_job_lifecycle_stamps_last_ingested(api_client):
    source = _create_source(api_client).json()

    job = api_client.post(
        f"/api/v1/data-sources/{source['id']}/ingestion-jobs", json={}
    )
    assert job.status_code == 201
    assert job.json()["job_status"] == "queued"

    completed = api_client.patch(
        f"/api/v1/ingestion-jobs/{job.json()['id']}",
        json={
            "job_status": "completed",
            "records_processed": 42,
            "records_rejected": 2,
            "completed_at": "2026-01-15T10:30:00Z",
        },
    )
    assert completed.status_code == 200
    assert completed.json()["records_processed"] == 42

    refreshed = api_client.get(f"/api/v1/data-sources/{source['id']}").json()
    assert refreshed["last_ingested_at"] is not None

    jobs = api_client.get(
        f"/api/v1/data-sources/{source['id']}/ingestion-jobs"
    ).json()
    assert len(jobs) == 1


def test_quality_report_create_list_and_validation(api_client):
    source = _create_source(api_client).json()

    report = api_client.post(
        f"/api/v1/data-sources/{source['id']}/quality-reports",
        json={
            "completeness_score": 0.98,
            "accuracy_status": "reviewed",
            "missing_records": 3,
            "validation_errors": [{"field": "value", "issue": "missing"}],
        },
    )
    assert report.status_code == 201
    assert report.json()["completeness_score"] == 0.98

    reports = api_client.get(
        f"/api/v1/data-sources/{source['id']}/quality-reports"
    ).json()
    assert len(reports) == 1

    invalid = api_client.post(
        f"/api/v1/data-sources/{source['id']}/quality-reports",
        json={"completeness_score": 1.5},
    )
    assert invalid.status_code == 422


def test_provenance_counts(api_client):
    source = _create_source(api_client).json()
    api_client.post(f"/api/v1/data-sources/{source['id']}/ingestion-jobs", json={})
    api_client.post(
        f"/api/v1/data-sources/{source['id']}/quality-reports",
        json={"completeness_score": 1.0},
    )

    provenance = api_client.get(f"/api/v1/data-sources/{source['id']}/provenance")

    assert provenance.status_code == 200
    body = provenance.json()
    assert body["data_source"]["id"] == source["id"]
    assert body["ingestion_jobs"] == 1
    assert body["quality_reports"] == 1
    assert body["observations"] == 0
