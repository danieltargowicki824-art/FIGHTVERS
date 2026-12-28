from fastapi.testclient import TestClient


def test_openapi_core_paths_present(api_client: TestClient) -> None:
    schema = api_client.get("/openapi.json").json()
    paths = schema.get("paths", {})

    expected = [
        "/health",
        "/auth/players",
        "/auth/accounts/register",
        "/auth/login",
        "/fighters",
        "/fighters/leaderboard",
        "/fights/simulate",
        "/challenges",
        "/seasons",
    ]
    for path in expected:
        assert path in paths, f"Missing OpenAPI path: {path}"
