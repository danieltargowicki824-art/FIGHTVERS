from fastapi.testclient import TestClient


def test_openapi_exposes_challenges_routes(api_client: TestClient) -> None:
    resp = api_client.get("/openapi.json")
    assert resp.status_code == 200, resp.text
    paths = resp.json().get("paths", {})

    assert "/challenges" in paths
    assert any(path.startswith("/challenges/{challenge_id}/accept") for path in paths)
    assert any(path.startswith("/challenges/{challenge_id}/decline") for path in paths)


def test_challenge_not_found_and_invalid_accept_contracts(api_client: TestClient) -> None:
    missing = api_client.post("/challenges/999999/accept")
    assert missing.status_code in (401, 403, 404, 422)

    decline_missing = api_client.post("/challenges/999999/decline")
    assert decline_missing.status_code in (401, 403, 404, 422)