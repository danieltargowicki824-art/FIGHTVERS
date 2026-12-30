from fastapi.testclient import TestClient


def test_training_sessions_endpoints_in_openapi(api_client: TestClient) -> None:
    resp = api_client.get("/openapi.json")
    assert resp.status_code == 200, resp.text
    paths = resp.json().get("paths", {})

    assert "/training/profiles" in paths
    assert "/training/sessions" in paths
    assert "/training/sessions/{session_id}/complete" in paths


def test_complete_missing_training_session_contract(api_client: TestClient) -> None:
    resp = api_client.post("/training/sessions/999999/complete")
    assert resp.status_code in (401, 403, 404)