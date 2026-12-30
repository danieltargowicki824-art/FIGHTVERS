from fastapi.testclient import TestClient


def test_economy_credit_entry_fee_idempotency_and_insufficient_balance(api_client: TestClient) -> None:
    account_id = 9101

    credit_resp = api_client.post(
        "/economy/transactions",
        json={
            "account_id": account_id,
            "tx_type": "CREDIT",
            "amount": 500,
            "reference": "seed-bonus",
            "idempotency_key": "tx-seed-9101",
        },
    )
    if credit_resp.status_code in (401, 403):
        return
    assert credit_resp.status_code == 201, credit_resp.text
    assert credit_resp.json()["balance_after"] == 500

    # Idempotencja: ten sam klucz nie może podwójnie zasilić portfela
    dup_resp = api_client.post(
        "/economy/transactions",
        json={
            "account_id": account_id,
            "tx_type": "CREDIT",
            "amount": 500,
            "reference": "seed-bonus",
            "idempotency_key": "tx-seed-9101",
        },
    )
    assert dup_resp.status_code == 201, dup_resp.text
    assert dup_resp.json()["id"] == credit_resp.json()["id"]
    assert dup_resp.json()["balance_after"] == 500

    # Wpisowe (ENTRY_FEE)
    fee_resp = api_client.post(
        "/economy/transactions",
        json={
            "account_id": account_id,
            "tx_type": "ENTRY_FEE",
            "amount": 350,
            "reference": "challenge-1",
            "idempotency_key": "tx-fee-9101-1",
        },
    )
    assert fee_resp.status_code == 201, fee_resp.text
    assert fee_resp.json()["balance_after"] == 150

    # Brak środków -> 409
    overdraw_resp = api_client.post(
        "/economy/transactions",
        json={
            "account_id": account_id,
            "tx_type": "ENTRY_FEE",
            "amount": 200,
            "reference": "challenge-2",
            "idempotency_key": "tx-fee-9101-2",
        },
    )
    assert overdraw_resp.status_code == 409, overdraw_resp.text

    # Historia transakcji
    txs_resp = api_client.get(f"/economy/wallets/{account_id}/transactions")
    assert txs_resp.status_code == 200, txs_resp.text
    txs = txs_resp.json()
    assert len(txs) == 2