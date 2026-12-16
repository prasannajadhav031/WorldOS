import uuid


def _unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _variable_id(api_client, code="electricity_generation_gwh"):
    variables = api_client.get("/api/v1/variables").json()
    return next(v["id"] for v in variables if v["variable_code"] == code)


def _create_source(api_client):
    return api_client.post(
        "/api/v1/data-sources",
        json={
            "provider_name": _unique("Obs Provider"),
            "dataset_name": _unique("obs-dataset"),
            "licence": "CC-BY-4.0 (test fixture)",
        },
    ).json()


def _global_region_id(api_client):
    regions = api_client.get(
        "/api/v1/world/regions", params={"region_type": "global"}
    ).json()
    return next(r["id"] for r in regions if r["region_code"] == "global")


def _create_observation(api_client, source_id, **overrides):
    payload = {
        "variable_id": _variable_id(api_client),
        "data_source_id": source_id,
        "value": 123.5,
        "observed_at": "2024-01-15T10:30:00Z",
        "region_id": _global_region_id(api_client),
    }
    payload.update(overrides)
    return api_client.post("/api/v1/observations", json=payload)


def test_create_observation_fills_unit_and_embeds_provenance(api_client):
    source = _create_source(api_client)

    created = _create_observation(
        api_client,
        source["id"],
        metadata={"measurement_method": "test-fixture", "spatial_resolution": "state"},
    )

    assert created.status_code == 201
    body = created.json()
    assert body["unit"] == "GWh"  # filled from the variable definition (§5.16)
    assert body["status"] == "OBSERVED"
    assert body["data_source"]["provider_name"] == source["provider_name"]
    assert body["data_source"]["licence"] == "CC-BY-4.0 (test fixture)"
    assert body["metadata"]["measurement_method"] == "test-fixture"

    fetched = api_client.get(f"/api/v1/observations/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["metadata"]["spatial_resolution"] == "state"


def test_create_observation_rejects_unknown_references(api_client):
    source = _create_source(api_client)

    assert _create_observation(
        api_client, source["id"], variable_id=str(uuid.uuid4())
    ).status_code == 422
    assert _create_observation(
        api_client, str(uuid.uuid4())
    ).status_code == 422
    assert _create_observation(
        api_client, source["id"], entity_id=str(uuid.uuid4())
    ).status_code == 422
    assert _create_observation(
        api_client, source["id"], region_id=str(uuid.uuid4())
    ).status_code == 422


def test_create_observation_confidence_range_validated(api_client):
    source = _create_source(api_client)
    response = _create_observation(api_client, source["id"], confidence_score=2.0)
    assert response.status_code == 422


def test_observation_estimated_status_and_list_filters(api_client):
    source = _create_source(api_client)
    created = _create_observation(
        api_client,
        source["id"],
        status="ESTIMATED",
        confidence_score=0.7,
        uncertainty_metadata={"range": [100.0, 150.0]},
    ).json()
    assert created["status"] == "ESTIMATED"

    by_status = api_client.get(
        "/api/v1/observations",
        params={"data_source_id": source["id"], "status": "ESTIMATED"},
    ).json()
    assert [o["id"] for o in by_status] == [created["id"]]

    in_range = api_client.get(
        "/api/v1/observations",
        params={
            "data_source_id": source["id"],
            "observed_from": "2024-01-01T00:00:00Z",
            "observed_to": "2024-01-31T23:59:59Z",
        },
    ).json()
    assert [o["id"] for o in in_range] == [created["id"]]

    out_of_range = api_client.get(
        "/api/v1/observations",
        params={
            "data_source_id": source["id"],
            "observed_from": "2025-01-01T00:00:00Z",
        },
    ).json()
    assert out_of_range == []


def test_variable_history_chronological(api_client):
    source = _create_source(api_client)
    variable_id = _variable_id(api_client)
    _create_observation(api_client, source["id"], value=200.0, observed_at="2024-02-01T00:00:00Z")
    _create_observation(api_client, source["id"], value=100.0, observed_at="2024-01-01T00:00:00Z")

    history = api_client.get(f"/api/v1/variables/{variable_id}/history")
    # History is variable-wide; filter client-side to this test's source.
    assert history.status_code == 200
    values = [o["value"] for o in history.json() if o["data_source_id"] == source["id"]]
    assert values == [100.0, 200.0]  # chronological, not insertion order


def test_observations_are_immutable_via_api(api_client):
    source = _create_source(api_client)
    created = _create_observation(api_client, source["id"]).json()

    response = api_client.patch(
        f"/api/v1/observations/{created['id']}", json={"value": 999.0}
    )
    assert response.status_code == 405


def test_provenance_counts_observations(api_client):
    source = _create_source(api_client)
    _create_observation(api_client, source["id"])
    _create_observation(api_client, source["id"], observed_at="2024-01-16T00:00:00Z")

    provenance = api_client.get(f"/api/v1/data-sources/{source['id']}/provenance").json()
    assert provenance["observations"] == 2
