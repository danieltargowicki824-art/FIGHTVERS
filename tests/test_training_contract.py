from fastapi.testclient import TestClient


def test_training_profiles_contract(api_client: TestClient) -> None:
    resp = api_client.get("/training/profiles")
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert isinstance(data, list)
    types = {item["training_type"] for item in data}
    assert {"TECHNICAL", "SPARRING", "REST", "RECOVERY"}.issubset(types)


def test_training_session_missing_fighter_returns_404(api_client: TestClient) -> None:
    resp = api_client.post(
        "/training/sessions",
        json={"fighter_id": 999999, "training_type": "TECHNICAL"},
    )
    assert resp.status_code in (401, 403, 404)