from fastapi.testclient import TestClient
from apps.api.modules.auth.rate_limit import login_rate_limiter


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/auth/login", json={"identifier": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_female_weight_classes_and_profile_patch(api_client: TestClient):
    login_rate_limiter.reset()
    client = api_client

    player = client.post("/auth/players").json()
    acc = client.post(
        "/auth/accounts/register",
        json={
            "player_id": player["id"],
            "username": "w_mgr",
            "email": "wmgr@example.com",
            "password": "SecretPass123!",
        },
    )
    assert acc.status_code == 201, acc.text
    acc_data = acc.json()
    headers = _login_headers(client, "wmgr@example.com", "SecretPass123!")

    for wc in ("W_SW", "W_FLY", "W_BW", "W_FW"):
        resp = client.post(
            "/fighters",
            headers=headers,
            json={
                "account_id": acc_data["id"],
                "ring_name": f"Queen_{wc}",
                "gender": "FEMALE",
                "weight_class": wc,
            },
        )
        assert resp.status_code == 201, resp.text

    mismatch = client.post(
        "/fighters",
        headers=headers,
        json={
            "account_id": acc_data["id"],
            "ring_name": "Mismatch_Fighter",
            "gender": "FEMALE",
            "weight_class": "M_HW",
        },
    )
    assert mismatch.status_code in (400, 422)

    fighters = client.get(f"/fighters/account/{acc_data['id']}").json()
    target_id = fighters[0]["id"]
    patched = client.patch(
        f"/fighters/{target_id}",
        headers=headers,
        json={"stance": "SOUTHPAW", "weight_class": "W_BW"},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["stance"] == "SOUTHPAW"
    assert patched.json()["weight_class"] == "W_BW"


def test_account_limit_enforced_at_api(api_client: TestClient):
    login_rate_limiter.reset()
    client = api_client
    player = client.post("/auth/players").json()

    codes = []
    for idx in range(5):
        resp = client.post(
            "/auth/accounts/register",
            json={
                "player_id": player["id"],
                "username": f"limit_user_{idx}",
                "email": f"limit{idx}@example.com",
                "password": "SecretPass123!",
            },
        )
        codes.append(resp.status_code)

    assert codes.count(201) == 3
    assert codes[3:].count(409) == 2
