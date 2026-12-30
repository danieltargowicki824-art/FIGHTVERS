from fastapi.testclient import TestClient


def test_openapi_exposes_physiology_routes(api_client: TestClient) -> None:
    resp = api_client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})

    physiology_paths = [p for p in paths if p.startswith("/physiology")]
    assert physiology_paths, "Missing /physiology routes in OpenAPI schema"


def test_physiology_requires_auth_or_returns_not_found(api_client: TestClient) -> None:
    resp = api_client.get("/physiology/1")
    assert resp.status_code in (401, 403, 404, 422)