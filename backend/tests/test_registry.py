import uuid


def _entity_type_id(api_client, layer_code, type_code):
    layers = api_client.get("/api/v1/world/layers").json()
    layer = next(l for l in layers if l["layer_code"] == layer_code)
    detail = api_client.get(f"/api/v1/world/layers/{layer['id']}").json()
    return next(t["id"] for t in detail["entity_types"] if t["type_code"] == type_code)


def _unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _create_entity(api_client, **overrides):
    type_id = _entity_type_id(
        api_client, "09_energy_and_electricity_systems", "power_plant"
    )
    payload = {
        "entity_type_id": type_id,
        "entity_name": _unique("TASK02 Test Plant"),
        "country_code": "IN",
        "latitude": 28.61,
        "longitude": 77.21,
        "external_id": _unique("task02-test"),
        "attributes": {"fuel": "test-fixture"},
    }
    payload.update(overrides)
    return api_client.post("/api/v1/entities", json=payload)


def test_create_and_get_entity_defaults_to_unknown(api_client):
    created = _create_entity(api_client)

    assert created.status_code == 201
    body = created.json()
    assert body["data_status"] == "UNKNOWN"
    assert body["operational_status"] == "unknown"
    assert body["entity_type_code"] == "power_plant"
    assert body["layer_code"] == "09_energy_and_electricity_systems"
    assert body["attributes"] == {"fuel": "test-fixture"}

    fetched = api_client.get(f"/api/v1/entities/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["entity_name"] == body["entity_name"]


def test_list_entities_filters(api_client):
    created = _create_entity(api_client).json()

    by_name = api_client.get(
        "/api/v1/entities", params={"q": created["entity_name"]}
    ).json()
    assert [e["id"] for e in by_name] == [created["id"]]

    by_country = api_client.get(
        "/api/v1/entities", params={"country_code": "IN"}
    ).json()
    assert created["id"] in {e["id"] for e in by_country}

    by_status = api_client.get(
        "/api/v1/entities", params={"data_status": "UNKNOWN"}
    ).json()
    assert created["id"] in {e["id"] for e in by_status}


def test_create_entity_with_unknown_type_rejected(api_client):
    response = api_client.post(
        "/api/v1/entities",
        json={
            "entity_type_id": str(uuid.uuid4()),
            "entity_name": _unique("Bogus Plant"),
        },
    )
    assert response.status_code == 422


def test_create_entity_invalid_latitude_rejected(api_client):
    response = _create_entity(api_client, latitude=91.0)
    assert response.status_code == 422


def test_patch_entity_updates_only_provided_fields(api_client):
    created = _create_entity(api_client).json()

    patched = api_client.patch(
        f"/api/v1/entities/{created['id']}",
        json={
            "description": "Updated by TASK 02 test",
            "data_status": "ESTIMATED",
            "confidence_score": 0.5,
        },
    )

    assert patched.status_code == 200
    body = patched.json()
    assert body["description"] == "Updated by TASK 02 test"
    assert body["data_status"] == "ESTIMATED"
    assert body["entity_name"] == created["entity_name"]


def test_get_unknown_entity_404(api_client):
    assert api_client.get(f"/api/v1/entities/{uuid.uuid4()}").status_code == 404


def test_relationships_empty_until_dependency_engine(api_client):
    created = _create_entity(api_client).json()

    response = api_client.get(f"/api/v1/entities/{created['id']}/relationships")
    assert response.status_code == 200
    assert response.json() == []

    missing = api_client.get(f"/api/v1/entities/{uuid.uuid4()}/relationships")
    assert missing.status_code == 404


def test_region_create_get_duplicate_and_unknown_parent(api_client):
    regions = api_client.get(
        "/api/v1/world/regions", params={"region_type": "global"}
    ).json()
    global_region = next(r for r in regions if r["region_code"] == "global")

    code = _unique("test-region")
    created = api_client.post(
        "/api/v1/world/regions",
        json={
            "region_code": code,
            "region_name": "TASK02 Test Region",
            "region_type": "national",
            "parent_region_id": global_region["id"],
            "country_code": "IN",
        },
    )
    assert created.status_code == 201
    assert created.json()["parent_region_id"] == global_region["id"]

    fetched = api_client.get(f"/api/v1/world/regions/{created.json()['id']}")
    assert fetched.status_code == 200

    duplicate = api_client.post(
        "/api/v1/world/regions",
        json={
            "region_code": code,
            "region_name": "Duplicate",
            "region_type": "national",
        },
    )
    assert duplicate.status_code == 409

    unknown_parent = api_client.post(
        "/api/v1/world/regions",
        json={
            "region_code": _unique("orphan-region"),
            "region_name": "Orphan",
            "region_type": "national",
            "parent_region_id": str(uuid.uuid4()),
        },
    )
    assert unknown_parent.status_code == 422
