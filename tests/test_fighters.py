
def test_fighter_creation_constraints_and_leaderboard(api_client):
    client = api_client
    no_auth = client.post("/fighters", json={"account_id": 999, "ring_name": "Ghost", "gender": "MALE", "weight_class": "M_MW"})
    assert no_auth.status_code == 401

    p = client.post("/auth/players").json()
    acc1 = client.post(
        "/auth/accounts/register",
        json={"player_id": p["id"], "username": "mgr1", "email": "mgr1@example.com", "password": "SecretPass123!"},
    ).json()
    acc2 = client.post(
        "/auth/accounts/register",
        json={"player_id": p["id"], "username": "mgr2", "email": "mgr2@example.com", "password": "SecretPass123!"},
    ).json()

    token1 = client.post("/auth/login", json={"identifier": "mgr1@example.com", "password": "SecretPass123!"}).json()["access_token"]
    headers1 = {"Authorization": f"Bearer {token1}"}

    no_acc = client.post("/fighters", headers=headers1, json={"account_id": 999, "ring_name": "Ghost", "gender": "MALE", "weight_class": "M_MW"})
    assert no_acc.status_code == 403

    forbidden = client.post("/fighters", headers=headers1, json={"account_id": acc2["id"], "ring_name": "Other", "gender": "MALE", "weight_class": "M_MW"})
    assert forbidden.status_code == 403

    ok = client.post("/fighters", headers=headers1, json={"account_id": acc1["id"], "ring_name": "Iron Wolf", "gender": "MALE", "weight_class": "M_MW"})
    assert ok.status_code == 201
    fighter = ok.json()
    assert fighter["wins"] == 0

    got = client.get(f"/fighters/{fighter['id']}")
    assert got.status_code == 200
    assert got.json()["ring_name"] == "Iron Wolf"

    missing = client.get("/fighters/99999")
    assert missing.status_code == 404

    roster = client.get(f"/fighters/account/{acc1['id']}")
    assert roster.status_code == 200
    assert len(roster.json()) == 1

    lb = client.get("/fighters/leaderboard", params={"gender": "MALE", "weight_class": "M_MW", "limit": 10})
    assert lb.status_code == 200
    assert len(lb.json()) == 1

    bad_lb = client.get("/fighters/leaderboard", params={"weight_class": "INVALID"})
    assert bad_lb.status_code == 400

    dup = client.post("/fighters", headers=headers1, json={"account_id": acc1["id"], "ring_name": "Iron Wolf", "gender": "MALE", "weight_class": "M_LW"})
    assert dup.status_code == 409
