from apps.api.modules.auth.rate_limit import login_rate_limiter


def test_auth_register_login_and_rate_limit(api_client):
    client = api_client
    login_rate_limiter.reset()
    try:
        p = client.post("/auth/players")
        assert p.status_code == 201
        player_id = p.json()["id"]

        reg = client.post(
            "/auth/accounts/register",
            json={
                "player_id": player_id,
                "username": "fighter_one",
                "email": "one@example.com",
                "password": "StrongPassword123!",
            },
        )
        assert reg.status_code == 201

        for _ in range(5):
            bad = client.post("/auth/login", json={"identifier": "one@example.com", "password": "WrongPassword!"})
            assert bad.status_code == 401

        limited = client.post("/auth/login", json={"identifier": "one@example.com", "password": "WrongPassword!"})
        assert limited.status_code == 429

        login_rate_limiter.reset()
        ok = client.post("/auth/login", json={"identifier": "one@example.com", "password": "StrongPassword123!"})
        assert ok.status_code == 200
        assert "access_token" in ok.json()
    finally:
        login_rate_limiter.reset()
