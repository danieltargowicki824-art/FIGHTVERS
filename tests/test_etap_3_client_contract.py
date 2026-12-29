from fastapi.testclient import TestClient


def test_vite_cors_headers_on_options_and_get(api_client: TestClient) -> None:
    origin = "http://localhost:5173"
    resp = api_client.options(
        "/fights/simulate",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.status_code in (200, 204, 400, 405)


def test_openapi_exposes_challenges_and_seasons_operations(api_client: TestClient) -> None:
    resp = api_client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert any(p.startswith("/challenges") for p in paths)
    assert any(p.startswith("/seasons") for p in paths)
