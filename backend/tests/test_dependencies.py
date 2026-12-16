import uuid

import pytest


def _variable_id(api_client, code):
    variables = api_client.get("/api/v1/variables").json()
    return next(v["id"] for v in variables if v["variable_code"] == code)


def test_seeded_dependencies_registered(api_client):
    deps = api_client.get("/api/v1/dependencies").json()
    pairs = {(d["source_code"], d["target_code"]) for d in deps}
    assert ("gdp_billion_usd", "electricity_demand_gwh") in pairs
    assert ("electricity_generation_gwh", "energy_emissions_million_tonnes_co2e") in pairs
    emissions = next(
        d for d in deps if d["target_code"] == "energy_emissions_million_tonnes_co2e"
    )
    assert emissions["validation_status"] == "structural"
    assert emissions["parameter_definition"]["elasticity"] == 1.0


def test_create_dependency_and_duplicate_conflict(api_client):
    payload = {
        "source_variable_id": _variable_id(api_client, "forest_cover_percent"),
        "target_variable_id": _variable_id(api_client, "pm25_concentration_ug_m3"),
        "relationship_type": f"test_link_{uuid.uuid4().hex[:6]}",
        "influence_direction": "negative",
        "parameter_definition": {"elasticity": 0.1},
        "time_delay_years": 3,
        "confidence_level": 0.2,
        "evidence_reference": "test fixture",
    }
    created = api_client.post("/api/v1/dependencies", json=payload)
    assert created.status_code == 201
    assert created.json()["source_code"] == "forest_cover_percent"

    duplicate = api_client.post("/api/v1/dependencies", json=payload)
    assert duplicate.status_code == 409


def test_create_dependency_constraint_checks(api_client):
    demand_id = _variable_id(api_client, "electricity_demand_gwh")

    self_loop = api_client.post(
        "/api/v1/dependencies",
        json={
            "source_variable_id": demand_id,
            "target_variable_id": demand_id,
            "relationship_type": "self_test",
            "influence_direction": "positive",
        },
    )
    assert self_loop.status_code == 422

    unknown = api_client.post(
        "/api/v1/dependencies",
        json={
            "source_variable_id": str(uuid.uuid4()),
            "target_variable_id": demand_id,
            "relationship_type": "unknown_test",
            "influence_direction": "positive",
        },
    )
    assert unknown.status_code == 422

    negative_delay = api_client.post(
        "/api/v1/dependencies",
        json={
            "source_variable_id": _variable_id(api_client, "gdp_billion_usd"),
            "target_variable_id": demand_id,
            "relationship_type": "delay_test",
            "influence_direction": "positive",
            "time_delay_years": -1,
        },
    )
    assert negative_delay.status_code == 422


def test_patch_dependency_validation_status(api_client):
    deps = api_client.get(
        "/api/v1/dependencies", params={"validation_status": "assumed_v1"}
    ).json()
    target = deps[0]

    patched = api_client.patch(
        f"/api/v1/dependencies/{target['id']}",
        json={"validation_status": "reviewed_v1"},
    )
    assert patched.status_code == 200
    assert patched.json()["validation_status"] == "reviewed_v1"

    assert api_client.get(f"/api/v1/dependencies/{uuid.uuid4()}").status_code == 404


def test_graph_contains_nodes_and_edges(api_client):
    graph = api_client.get("/api/v1/dependencies/graph").json()
    codes = {n["variable_code"] for n in graph["nodes"]}
    assert {"gdp_billion_usd", "electricity_demand_gwh"} <= codes
    assert any(
        e["source_code"] == "gdp_billion_usd"
        and e["target_code"] == "electricity_demand_gwh"
        and e["elasticity"] == pytest.approx(0.8)
        for e in graph["edges"]
    )


def test_dependency_impact_gdp_to_demand_with_delay(api_client):
    response = api_client.post(
        "/api/v1/analytics/dependency-impact",
        json={"variable_code": "gdp_billion_usd", "change_percent": 10.0, "region_code": "IN"},
    )
    assert response.status_code == 200
    body = response.json()
    demand = [
        i for i in body["impacts"]
        if i["variable_code"] == "electricity_demand_gwh" and i["arrival_offset_years"] == 1
    ]
    assert demand and demand[0]["effect_percent"] == pytest.approx(8.0)
    assert body["assumptions"]
    # The gdp<->demand<->generation feedback loop is detected, not hidden.
    assert body["cycles_detected"]


def test_dependency_impact_tax_path_and_unknowns(api_client):
    response = api_client.post(
        "/api/v1/analytics/dependency-impact",
        json={
            "variable_code": "government_energy_tax_rate_percent",
            "change_percent": -20.0,
            "region_code": "IN",
        },
    )
    assert response.status_code == 200
    paths = [tuple(i["path"]) for i in response.json()["impacts"]]
    assert any(
        "electricity_price_per_kwh" in path and "electricity_demand_gwh" in path
        for path in paths
    )

    unknown_var = api_client.post(
        "/api/v1/analytics/dependency-impact",
        json={"variable_code": "no_such_variable", "change_percent": 5.0},
    )
    assert unknown_var.status_code == 404

    unknown_region = api_client.post(
        "/api/v1/analytics/dependency-impact",
        json={
            "variable_code": "gdp_billion_usd",
            "change_percent": 5.0,
            "region_code": "XX",
        },
    )
    assert unknown_region.status_code == 404
