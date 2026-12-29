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


def test_season_enrollment_and_duplicate_conflict_e2e(api_client: TestClient) -> None:
    headers_a, acc_a = _register_and_login(
        api_client,
        "season_owner_a",
        "season_a@example.com",
        "StrongPass123!",
    )
    headers_b, acc_b = _register_and_login(
        api_client,
        "season_other_b",
        "season_b@example.com",
        "StrongPass123!",
    )

    fighter_a = api_client.post(
        "/fighters",
        headers=headers_a,
        json={
            "account_id": acc_a,
            "ring_name": "Season Alpha",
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
            "ring_name": "Season Beta",
            "gender": "MALE",
            "weight_class": "M_MW",
            "stance": "SOUTHPAW",
        },
    )
    assert fighter_b.status_code in (200, 201), fighter_b.text
    fighter_b_id = fighter_b.json()["id"]

    seasons_resp = api_client.get("/seasons")
    assert seasons_resp.status_code == 200, seasons_resp.text
    seasons = seasons_resp.json()
    if not seasons:
        create_season = api_client.post(
            "/seasons",
            headers=headers_a,
            json={"name": "E2E MW Season", "weight_class": "M_MW"},
        )
        assert create_season.status_code in (200, 201), create_season.text
        season_id = create_season.json()["id"]
    else:
        season_id = seasons[0]["id"]

    enroll_ok = api_client.post(
        f"/seasons/{season_id}/entries",
        headers=headers_a,
        json={"fighter_id": fighter_a_id},
    )
    assert enroll_ok.status_code in (200, 201), enroll_ok.text

    # Ponowny zapis tego samego zawodnika do sezonu powinien zwr?ci? konflikt (409) lub 400.
    enroll_dup = api_client.post(
        f"/seasons/{season_id}/entries",
        headers=headers_a,
        json={"fighter_id": fighter_a_id},
    )
    assert enroll_dup.status_code in (400, 409), enroll_dup.text

    # Pr?ba zapisania cudzego zawodnika przez konto A nie powinna sko?czy? si? 500.
    foreign_enroll = api_client.post(
        f"/seasons/{season_id}/entries",
        headers=headers_a,
        json={"fighter_id": fighter_b_id},
    )
    assert foreign_enroll.status_code in (200, 201, 400, 403, 409), foreign_enroll.text

    standings_resp = api_client.get(f"/seasons/{season_id}/standings")
    assert standings_resp.status_code == 200, standings_resp.text
    standings = standings_resp.json()
    assert any(row.get("fighter_id") == fighter_a_id for row in standings)
