from fastapi.testclient import TestClient
from apps.api.modules.auth.rate_limit import login_rate_limiter

def test_seasons_create_list_and_validation(api_client: TestClient):
    login_rate_limiter.reset()
    client = api_client

    p1 = client.post("/auth/players").json()
    p2 = client.post("/auth/players").json()

    acc1 = client.post(
        "/auth/accounts/register",
        json={"player_id": p1["id"], "username": "season_admin", "email": "sa@example.com", "password": "SecretPass123!"},
    )
    assert acc1.status_code == 201, acc1.text
    acc1_data = acc1.json()

    acc2 = client.post(
        "/auth/accounts/register",
        json={"player_id": p2["id"], "username": "season_guest", "email": "sg@example.com", "password": "SecretPass123!"},
    )
    assert acc2.status_code == 201, acc2.text
    acc2_data = acc2.json()

    h1 = {"Authorization": f"Bearer {client.post('/auth/login', json={'identifier': 'sa@example.com', 'password': 'SecretPass123!'}).json()['access_token']}"}
    h2 = {"Authorization": f"Bearer {client.post('/auth/login', json={'identifier': 'sg@example.com', 'password': 'SecretPass123!'}).json()['access_token']}"}

    bad = client.post("/seasons", headers=h1, json={"name": "Bad Season", "weight_class": "INVALID"})
    assert bad.status_code == 400

    created = client.post("/seasons", headers=h1, json={"name": "Season 1 MW", "weight_class": "m_mw"})
    assert created.status_code == 201, created.text
    season_id = created.json()["id"]
    assert created.json()["weight_class"] == "M_MW"
    assert created.json()["status"] == "ACTIVE"

    dup = client.post("/seasons", headers=h1, json={"name": "Season 1 MW", "gender": "MALE", "weight_class": "M_MW"})
    assert dup.status_code == 409

    listed = client.get("/seasons", params={"gender": "MALE", "weight_class": "M_MW"})
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    f_mw = client.post("/fighters", headers=h1, json={"account_id": acc1_data["id"], "ring_name": "MW Champ", "gender": "MALE", "weight_class": "M_MW"})
    assert f_mw.status_code == 201, f_mw.text
    f_mw_id = f_mw.json()["id"]

    f_ww = client.post("/fighters", headers=h2, json={"account_id": acc2_data["id"], "ring_name": "WW Guy", "gender": "MALE", "weight_class": "M_WW"})
    assert f_ww.status_code == 201, f_ww.text
    f_ww_id = f_ww.json()["id"]

    wrong_class = client.post(f"/seasons/{season_id}/entries", headers=h2, json={"fighter_id": f_ww_id})
    assert wrong_class.status_code == 400

    forbidden_entry = client.post(f"/seasons/{season_id}/entries", headers=h2, json={"fighter_id": f_mw_id})
    assert forbidden_entry.status_code == 403

    ok_entry = client.post(f"/seasons/{season_id}/entries", headers=h1, json={"fighter_id": f_mw_id})
    assert ok_entry.status_code == 201, ok_entry.text

    dup_entry = client.post(f"/seasons/{season_id}/entries", headers=h1, json={"fighter_id": f_mw_id})
    assert dup_entry.status_code == 409

    standings = client.get(f"/seasons/{season_id}/standings")
    assert standings.status_code == 200
    assert len(standings.json()) == 1
    assert standings.json()[0]["fighter_id"] == f_mw_id


def test_season_standings_point_updates(db_session_factory):
    from apps.api.db import Base
    from apps.api.modules.auth.models import Account, Player
    from apps.api.modules.fighters.models import Fighter
    from apps.api.modules.seasons.service import create_season, enroll_fighter, list_standings, record_season_fight_result

    with db_session_factory() as db:
        p1 = Player()
        p2 = Player()
        db.add_all([p1, p2])
        db.flush()

        a1 = Account(player_id=p1.id, username="s_one", email="s1@example.com", password_hash="x")
        a2 = Account(player_id=p2.id, username="s_two", email="s2@example.com", password_hash="x")
        db.add_all([a1, a2])
        db.flush()

        f1 = Fighter(account_id=a1.id, ring_name="One", gender="MALE", weight_class="M_MW")
        f2 = Fighter(account_id=a2.id, ring_name="Two", gender="MALE", weight_class="M_MW")
        db.add_all([f1, f2])
        db.flush()

        season = create_season(db, name="Points Season M_MW", weight_class="M_MW")
        enroll_fighter(db, actor_account_id=a1.id, season_id=season.id, fighter_id=f1.id)
        enroll_fighter(db, actor_account_id=a2.id, season_id=season.id, fighter_id=f2.id)

        record_season_fight_result(db, season.id, f1.id, "WIN")
        record_season_fight_result(db, season.id, f2.id, "LOSS")
        record_season_fight_result(db, season.id, f2.id, "DRAW")

        standings = list_standings(db, season.id)
        assert [row.fighter_id for row in standings] == [f1.id, f2.id]
        assert standings[0].points == 3
        assert standings[1].points == 1
def test_season_fight_settlement_is_idempotent(db_session_factory):
    from apps.api.db import Base
    from apps.api.modules.auth.models import Account, Player
    from apps.api.modules.fighters.models import Fighter
    from apps.api.modules.seasons.service import create_season, enroll_fighter, record_season_fight_result

    with db_session_factory() as db:
        p1 = Player()
        db.add(p1)
        db.flush()
        a1 = Account(player_id=p1.id, username="idem_one", email="i1@example.com", password_hash="x")
        db.add(a1)
        db.flush()
        f1 = Fighter(account_id=a1.id, ring_name="Idem Champ", gender="MALE", weight_class="M_MW")
        db.add(f1)
        db.flush()

        season = create_season(db, name="Idem Season M_MW", weight_class="M_MW")
        enroll_fighter(db, actor_account_id=a1.id, season_id=season.id, fighter_id=f1.id)

        first = record_season_fight_result(db, season.id, f1.id, "WIN", fight_id=101)
        second = record_season_fight_result(db, season.id, f1.id, "WIN", fight_id=101)

        assert first is not None and second is not None
        assert first.points == 3
        assert first.wins == 1
        assert second.points == 3
        assert second.wins == 1