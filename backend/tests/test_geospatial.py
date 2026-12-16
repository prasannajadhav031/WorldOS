import uuid


def _unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def test_region_bbox_filter(api_client):
    code = _unique("bbox-region")
    created = api_client.post(
        "/api/v1/world/regions",
        json={
            "region_code": code,
            "region_name": "TASK02 BBox Test Region",
            "region_type": "city",
            "geometry": {"type": "Point", "coordinates": [77.2, 28.6]},
        },
    )
    assert created.status_code == 201

    inside = api_client.get(
        "/api/v1/world/regions", params={"bbox": "77,28,78,29"}
    ).json()
    assert code in {r["region_code"] for r in inside}

    outside = api_client.get(
        "/api/v1/world/regions", params={"bbox": "0,0,1,1"}
    ).json()
    assert code not in {r["region_code"] for r in outside}


def test_entity_bbox_filter(api_client):
    layers = api_client.get("/api/v1/world/layers").json()
    energy = next(l for l in layers if l["layer_code"] == "09_energy_and_electricity_systems")
    detail = api_client.get(f"/api/v1/world/layers/{energy['id']}").json()
    type_id = next(t["id"] for t in detail["entity_types"] if t["type_code"] == "power_plant")

    name = _unique("BBox Test Plant")
    created = api_client.post(
        "/api/v1/entities",
        json={
            "entity_type_id": type_id,
            "entity_name": name,
            "geometry": {"type": "Point", "coordinates": [77.2, 28.6]},
        },
    )
    assert created.status_code == 201

    inside = api_client.get(
        "/api/v1/entities", params={"bbox": "77,28,78,29", "q": name}
    ).json()
    assert [e["entity_name"] for e in inside] == [name]

    outside = api_client.get(
        "/api/v1/entities", params={"bbox": "0,0,1,1", "q": name}
    ).json()
    assert outside == []


def test_malformed_bbox_rejected(api_client):
    response = api_client.get("/api/v1/world/regions", params={"bbox": "not-a-bbox"})
    assert response.status_code == 422
