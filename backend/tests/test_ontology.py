import uuid

from app.db.seed import ENTITY_TYPES, LAYERS, VARIABLES


def _layer_by_code(api_client, code):
    layers = api_client.get("/api/v1/world/layers").json()
    return next(layer for layer in layers if layer["layer_code"] == code)


def test_twelve_world_layers_seeded(api_client):
    response = api_client.get("/api/v1/world/layers")

    assert response.status_code == 200
    layers = response.json()
    assert len(layers) == 12
    assert [layer["layer_code"] for layer in layers] == [code for code, _ in LAYERS]
    assert layers[8]["layer_name"] == "Energy and Electricity Systems"


def test_layer_detail_includes_entity_types_and_variables(api_client):
    energy_layer = _layer_by_code(api_client, "09_energy_and_electricity_systems")

    detail = api_client.get(f"/api/v1/world/layers/{energy_layer['id']}").json()

    type_codes = {t["type_code"] for t in detail["entity_types"]}
    assert {"power_plant", "electricity_substation"} <= type_codes
    variable_codes = {v["variable_code"] for v in detail["variables"]}
    # §1.8 MVP variables.
    assert {
        "electricity_generation_gwh",
        "electricity_demand_gwh",
        "industrial_electricity_consumption_gwh",
        "household_electricity_consumption_gwh",
        "electricity_price_per_kwh",
    } <= variable_codes


def test_unknown_layer_returns_404(api_client):
    response = api_client.get(f"/api/v1/world/layers/{uuid.uuid4()}")
    assert response.status_code == 404


def test_variables_list_detail_and_metadata(api_client):
    variables = api_client.get("/api/v1/variables").json()
    assert len(variables) == len(VARIABLES)

    generation = next(v for v in variables if v["variable_code"] == "electricity_generation_gwh")
    assert generation["unit"] == "GWh"

    detail = api_client.get(f"/api/v1/variables/{generation['id']}")
    metadata = api_client.get(f"/api/v1/variables/{generation['id']}/metadata")
    assert detail.status_code == 200
    assert metadata.status_code == 200
    assert detail.json()["variable_code"] == "electricity_generation_gwh"
    assert metadata.json()["unit"] == "GWh"


def test_variables_filtered_by_layer(api_client):
    energy_layer = _layer_by_code(api_client, "09_energy_and_electricity_systems")

    variables = api_client.get(
        "/api/v1/variables", params={"layer_id": energy_layer["id"]}
    ).json()

    assert variables
    assert all(v["layer_id"] == energy_layer["id"] for v in variables)


def test_variable_history_empty_until_ingestion_and_404_for_unknown(api_client):
    variables = api_client.get("/api/v1/variables").json()
    known_id = variables[0]["id"]

    history = api_client.get(f"/api/v1/variables/{known_id}/history")
    assert history.status_code == 200
    assert history.json() == []

    missing = api_client.get(f"/api/v1/variables/{uuid.uuid4()}/history")
    assert missing.status_code == 404


def test_overview_counts_match_seeded_ontology(api_client):
    overview = api_client.get("/api/v1/world/overview").json()

    assert overview["layers"] == 12
    assert overview["entity_types"] == sum(len(v) for v in ENTITY_TYPES.values())
    assert overview["variables"] == len(VARIABLES)
    # At least the seeded global/Earth root region.
    assert overview["geographic_regions"] >= 1
