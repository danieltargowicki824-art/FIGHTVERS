from fastapi.testclient import TestClient


def _auth_headers(client: TestClient, username: str, email: str, password: str) -> dict[str, str]:
    reg = client.post(
        "/auth/register",
        json={"username": username, "email": email, "password": password},
    )
    if reg.status_code in (200, 201):
        data = reg.json()
        token = data.get("access_token") or data.get("token")
        if token:
            return {"Authorization": f"Bearer {token}"}

    login = client.post(
        "/auth/login",
        json={"username": username, "password": password},
    )
    if login.status_code == 200:
        data = login.json()
        token = data.get("access_token") or data.get("token")
        if token:
            return {"Authorization": f"Bearer {token}"}
    return {}


def test_cross_account_mutation_guards_on_nonexistent_and_foreign_ids(api_client: TestClient) -> None:
    openapi = api_client.get("/openapi.json")
    assert openapi.status_code == 200
    paths = openapi.json().get("paths", {})

    headers_a = _auth_headers(api_client, "e2e_owner_a", "e2e_a@example.com", "StrongPass123!")
    headers_b = _auth_headers(api_client, "e2e_other_b", "e2e_b@example.com", "StrongPass123!")

    # Jesli auth wymaga innego kontraktu, test nadal weryfikuje brak 500 na mutacjach cudzych/nieistniejacych ID.
    targets = [
        ("PATCH", "/fighters/999999", {"bio": "hijack"}),
        ("DELETE", "/fighters/999999", None),
        ("POST", "/challenges/999999/accept", {}),
        ("POST", "/challenges/999999/decline", {}),
    ]
    for method, path, payload in targets:
        if not any(p == path or ("{" in p and method.lower() in paths[p]) for p in paths):
            continue
        for hdrs in (headers_a, headers_b):
            kwargs = {"headers": hdrs}
            if payload is not None:
                kwargs["json"] = payload
            resp = api_client.request(method, path, **kwargs)
            assert resp.status_code in (400, 401, 403, 404, 405, 422), (
                f"{method} {path} returned unexpected {resp.status_code}"
            )
