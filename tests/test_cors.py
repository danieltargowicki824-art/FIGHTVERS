from fastapi.testclient import TestClient


def test_cors_preflight_allows_local_vite_origin(api_client: TestClient) -> None:
    resp = api_client.options(
        "/fighters/leaderboard",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code in (200, 204)
