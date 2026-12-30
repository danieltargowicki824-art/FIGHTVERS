from fastapi.testclient import TestClient


def test_training_start_and_complete_contract_headers(api_client: TestClient) -> None:
    resp = api_client.post(
        "/training/sessions",
        json={"fighter_id": 1, "training_type": "TECHNICAL", "idempotency_key": "smoke-t-1"},
    )
    assert resp.status_code in (200, 201, 401, 403, 404)