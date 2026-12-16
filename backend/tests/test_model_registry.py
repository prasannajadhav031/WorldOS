import uuid


def _model_by_code(api_client, code):
    models = api_client.get("/api/v1/models").json()
    return next(m for m in models if m["model_code"] == code)


def test_seeded_models_registered(api_client):
    models = api_client.get("/api/v1/models").json()
    codes = {m["model_code"] for m in models}
    assert {
        "electricity_demand_model",
        "electricity_supply_model",
        "electricity_emissions_model",
        "electricity_economic_impact_model",
    } <= codes


def test_model_versions_include_parameters(api_client):
    demand = _model_by_code(api_client, "electricity_demand_model")

    versions = api_client.get(f"/api/v1/models/{demand['id']}/versions").json()

    assert len(versions) == 1
    params = {p["parameter_name"]: p["default_value"] for p in versions[0]["parameters"]}
    assert params["gdp_elasticity"] == 0.8
    assert params["industrial_share"] == 0.42
    assert versions[0]["validation_metrics"]["status"] == "uncalibrated"


def test_create_model_duplicate_conflict(api_client):
    code = f"test_model_{uuid.uuid4().hex[:8]}"
    payload = {"model_code": code, "model_name": "Test", "model_category": "test"}
    assert api_client.post("/api/v1/models", json=payload).status_code == 201
    assert api_client.post("/api/v1/models", json=payload).status_code == 409


def test_version_and_parameter_duplicates_conflict(api_client):
    demand = _model_by_code(api_client, "electricity_demand_model")
    version_id = api_client.get(f"/api/v1/models/{demand['id']}/versions").json()[0]["id"]

    dup_version = api_client.post(
        f"/api/v1/models/{demand['id']}/versions",
        json={"version_number": "1.0.0"},
    )
    assert dup_version.status_code == 409

    dup_param = api_client.post(
        f"/api/v1/models/{demand['id']}/versions/{version_id}/parameters",
        json={"parameter_name": "gdp_elasticity", "default_value": 1.0},
    )
    assert dup_param.status_code == 409

    new_param = api_client.post(
        f"/api/v1/models/{demand['id']}/versions/{version_id}/parameters",
        json={"parameter_name": "test_param", "default_value": 123},
    )
    assert new_param.status_code == 201


def test_unknown_model_404_and_validate_without_version_422(api_client):
    assert api_client.get(f"/api/v1/models/{uuid.uuid4()}").status_code == 404

    created = api_client.post(
        "/api/v1/models",
        json={
            "model_code": f"no_version_{uuid.uuid4().hex[:8]}",
            "model_name": "No Version",
            "model_category": "test",
        },
    ).json()
    response = api_client.post(
        f"/api/v1/models/{created['id']}/validate", json={"region_code": "IN"}
    )
    assert response.status_code == 422
