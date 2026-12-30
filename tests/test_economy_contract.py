from fastapi.testclient import TestClient


def test_economy_routes_exposed_in_openapi(api_client: TestClient) -> None:
    resp = api_client.get("/openapi.json")
    assert resp.status_code == 200, resp.text
    paths = resp.json().get("paths", {})

    assert "/economy/wallets/{account_id}" in paths
    assert "/economy/transactions" in paths
    assert "/economy/wallets/{account_id}/transactions" in paths


def test_economy_wallet_get_contract(api_client: TestClient) -> None:
    resp = api_client.get("/economy/wallets/1")
    assert resp.status_code in (200, 401, 403)
    if resp.status_code == 200:
        body = resp.json()
        assert body["account_id"] == 1
        assert "balance" in body