from fastapi.testclient import TestClient


def test_openapi_exposes_seasons_and_fights_contract_routes(api_client: TestClient) -> None:
    resp = api_client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})

    required = [
        "/seasons",
        "/seasons/{season_id}/standings",
        "/fights/simulate",
        "/fights/{fight_id}",
        "/fights/fighter/{fighter_id}",
    ]
    for path in required:
        assert path in paths, f"Missing OpenAPI contract path: {path}"


def test_seasons_standings_and_fights_not_found_contracts(api_client: TestClient) -> None:
    standings = api_client.get("/seasons/999999/standings")
    assert standings.status_code in (400, 404, 422)

    fight = api_client.get("/fights/999999")
    assert fight.status_code in (404, 422)

    fighter_fights = api_client.get("/fights/fighter/999999")
    assert fighter_fights.status_code in (200, 404, 422)
    if fighter_fights.status_code == 200:
        assert fighter_fights.json() == []