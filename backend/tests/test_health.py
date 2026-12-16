def test_health_endpoint(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "WORLDOS API"
    assert body["version"]
    assert body["environment"]


def test_health_sets_request_id_header(client):
    response = client.get("/api/v1/health")

    assert response.headers.get("x-request-id")


def test_root_identifies_service(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["health"] == "/api/v1/health"
