from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from apps.api.db import Base, get_db
from apps.api.main import app

def test_deterministic_fight_and_constraints():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    try:
        assert client.post("/fights/simulate", json={"fighter_a_id": 1, "fighter_b_id": 2}).status_code == 401

        p1 = client.post("/auth/players").json()
        p2 = client.post("/auth/players").json()
        a1 = client.post("/auth/accounts/register", json={"player_id": p1["id"], "username": "fight_c1", "email": "fight_c1@example.com", "password": "SecretPass123!"}).json()
        a2 = client.post("/auth/accounts/register", json={"player_id": p2["id"], "username": "fight_c2", "email": "fight_c2@example.com", "password": "SecretPass123!"}).json()

        t1 = client.post("/auth/login", json={"identifier": "fight_c1@example.com", "password": "SecretPass123!"}).json()["access_token"]
        t2 = client.post("/auth/login", json={"identifier": "fight_c2@example.com", "password": "SecretPass123!"}).json()["access_token"]
        h1 = {"Authorization": f"Bearer {t1}"}
        h2 = {"Authorization": f"Bearer {t2}"}

        f1 = client.post("/fighters", headers=h1, json={"account_id": a1["id"], "ring_name": "Alpha", "weight_class": "MW"}).json()
        f2 = client.post("/fighters", headers=h2, json={"account_id": a2["id"], "ring_name": "Beta", "weight_class": "MW"}).json()
        f_hw = client.post("/fighters", headers=h2, json={"account_id": a2["id"], "ring_name": "Titan", "weight_class": "HW"}).json()

        assert client.post("/fights/simulate", headers=h2, json={"fighter_a_id": f1["id"], "fighter_b_id": f2["id"]}).status_code == 403
        assert client.post("/fights/simulate", headers=h1, json={"fighter_a_id": f1["id"], "fighter_b_id": f1["id"]}).status_code == 409
        assert client.post("/fights/simulate", headers=h1, json={"fighter_a_id": f1["id"], "fighter_b_id": f_hw["id"]}).status_code == 409

        res1 = client.post("/fights/simulate", headers=h1, json={"fighter_a_id": f1["id"], "fighter_b_id": f2["id"], "seed": 123})
        res2 = client.post("/fights/simulate", headers=h1, json={"fighter_a_id": f1["id"], "fighter_b_id": f2["id"], "seed": 123})
        assert res1.status_code == 201
        assert res2.status_code == 201
        assert res1.json()["winner_id"] == res2.json()["winner_id"]
        assert res1.json()["summary_log"] == res2.json()["summary_log"]

        fight_id = res1.json()["id"]
        got = client.get(f"/fights/{fight_id}")
        assert got.status_code == 200
        assert got.json()["id"] == fight_id

        history = client.get(f"/fighters/{f1['id']}/fights")
        assert history.status_code == 404 or len(history.json()) >= 1
        hist_ok = client.get(f"/fights/fighter/{f1['id']}")
        assert hist_ok.status_code == 200
        assert len(hist_ok.json()) == 2
    finally:
        app.dependency_overrides.clear()

def test_simulate_fight_settles_active_season_standings():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from apps.api.db import Base
    from apps.api.modules.auth.models import Account, Player
    from apps.api.modules.fighters.models import Fighter
    from apps.api.modules.fights.service import simulate_fight
    from apps.api.modules.seasons.service import create_season, enroll_fighter, list_standings

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    with Session() as db:
        p1 = Player()
        p2 = Player()
        db.add_all([p1, p2])
        db.flush()

        a1 = Account(player_id=p1.id, username="f_one", email="f1@example.com", password_hash="x")
        a2 = Account(player_id=p2.id, username="f_two", email="f2@example.com", password_hash="x")
        db.add_all([a1, a2])
        db.flush()

        f1 = Fighter(account_id=a1.id, ring_name="Alpha", weight_class="MW", stance="ORTHODOX")
        f2 = Fighter(account_id=a2.id, ring_name="Beta", weight_class="MW", stance="SOUTHPAW")
        db.add_all([f1, f2])
        db.flush()

        season = create_season(db, name="Sim Season MW", weight_class="MW")
        enroll_fighter(db, actor_account_id=a1.id, season_id=season.id, fighter_id=f1.id)
        enroll_fighter(db, actor_account_id=a2.id, season_id=season.id, fighter_id=f2.id)

        fight = simulate_fight(db, f1.id, f2.id, seed=42, rounds=3)
        standings = list_standings(db, season.id)

        total_points = sum(e.points for e in standings)
        if fight.winner_id is None:
            assert total_points == 2
        else:
            assert total_points == 3
