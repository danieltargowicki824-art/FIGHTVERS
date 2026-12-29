from fastapi.testclient import TestClient


def _register_and_login(
    client: TestClient,
    username: str,
    email: str,
    password: str,
) -> tuple[dict[str, str], int]:
    player_resp = client.post("/auth/players")
    assert player_resp.status_code in (200, 201), player_resp.text
    player_id = player_resp.json()["id"]

    reg_resp = client.post(
        "/auth/accounts/register",
        json={
            "player_id": player_id,
            "username": username,
            "email": email,
            "password": password,
        },
    )
    assert reg_resp.status_code in (200, 201), reg_resp.text

    login_resp = client.post(
        "/auth/login",
        json={"identifier": username, "password": password},
    )
    assert login_resp.status_code == 200, login_resp.text
    body = login_resp.json()
    headers = {"Authorization": f"Bearer {body['access_token']}"}
    return headers, int(body["account_id"])


def test_real_cross_account_challenge_mutation_is_forbidden(api_client: TestClient) -> None:
    headers_a, acc_a = _register_and_login(
        api_client,
        "idor_owner_a",
        "idor_a@example.com",
        "StrongPass123!",
    )
    headers_b, acc_b = _register_and_login(
        api_client,
        "idor_intruder_b",
        "idor_b@example.com",
        "StrongPass123!",
    )

    fighter_a = api_client.post(
        "/fighters",
        headers=headers_a,
        json={
            "account_id": acc_a,
            "ring_name": "Iron Alpha",
            "gender": "MALE",
            "weight_class": "M_MW",
            "stance": "ORTHODOX",
        },
    )
    assert fighter_a.status_code in (200, 201), fighter_a.text
    fighter_a_id = fighter_a.json()["id"]

    fighter_b = api_client.post(
        "/fighters",
        headers=headers_b,
        json={
            "account_id": acc_b,
            "ring_name": "Shadow Beta",
            "gender": "MALE",
            "weight_class": "M_MW",
            "stance": "SOUTHPAW",
        },
    )
    assert fighter_b.status_code in (200, 201), fighter_b.text
    fighter_b_id = fighter_b.json()["id"]

    challenge_resp = api_client.post(
        "/challenges",
        headers=headers_a,
        json={
            "challenger_fighter_id": fighter_a_id,
            "challenged_fighter_id": fighter_b_id,
            "rounds": 3,
        },
    )
    assert challenge_resp.status_code in (200, 201), challenge_resp.text
    challenge_id = challenge_resp.json()["id"]

    # Konto A (nieb?d?ce stron?/obro?c? lub obce konto) nie powinno m?c mutowa? cudzego wyzwania wbrew regu?om w?asno?ci.
    foreign_accept = api_client.post(f"/challenges/{challenge_id}/accept", headers=headers_a)
    assert foreign_accept.status_code in (400, 403, 409), foreign_accept.text

    # Zwyk?y u?ytkownik spoza pojedynku / konto C nie mo?e zaakceptowa? ani odrzuci? wyzwania.
    headers_c, _ = _register_and_login(
        api_client,
        "idor_stranger_c",
        "idor_c@example.com",
        "StrongPass123!",
    )
    stranger_accept = api_client.post(f"/challenges/{challenge_id}/accept", headers=headers_c)
    stranger_decline = api_client.post(f"/challenges/{challenge_id}/decline", headers=headers_c)
    assert stranger_accept.status_code in (401, 403), stranger_accept.text
    assert stranger_decline.status_code in (401, 403), stranger_decline.text

    # Wyzwanie powinno pozosta? w stanie PENDING.
    list_resp = api_client.get("/challenges", headers=headers_a)
    assert list_resp.status_code == 200, list_resp.text
    items = list_resp.json()
    match = next((c for c in items if c["id"] == challenge_id), None)
    assert match is not None
    assert match["status"] == "PENDING"
