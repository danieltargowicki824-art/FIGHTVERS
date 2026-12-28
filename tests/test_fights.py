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
        p1_res = client.post("/auth/players")
        p2_res = client.post("/auth/players")
        assert p1_res.status_code == 201
        assert p2_res.status_code == 201
        p1 = p1_res.json()
        p2 = p2_res.json()

        a1_res = client.post("/auth/accounts/register", json={"player_id": p1["id"], "username": "fight_c1", "email": "fight_c1@example.com", "password": "SecretPass123!"})
        a2_res = client.post("/auth/accounts/register", json={"player_id": p2["id"], "username": "fight_c2", "email": "fight_c2@example.com", "password": "SecretPass123!"})
        assert a1_res.status_code == 201, a1_res.text
        assert a2_res.status_code == 201, a2_res.text
        a1 = a1_res.json()
        a2 = a2_res.json()

        f1_res = client.post("/fighters", json={"account_id": a1["id"], "ring_name": "Alpha", "weight_class": "MW"})
        f2_res = client.post("/fighters", json={"account_id": a2["id"], "ring_name": "Beta", "weight_class": "MW"})
        f_hw_res = client.post("/fighters", json={"account_id": a2["id"], "ring_name": "Titan", "weight_class": "HW"})
        assert f1_res.status_code == 201, f1_res.text
        assert f2_res.status_code == 201, f2_res.text
        assert f_hw_res.status_code == 201, f_hw_res.text
        f1 = f1_res.json()
        f2 = f2_res.json()
        f_hw = f_hw_res.json()

        assert client.post("/fights/simulate", json={"fighter_a_id": f1["id"], "fighter_b_id": f1["id"]}).status_code == 409
        assert client.post("/fights/simulate", json={"fighter_a_id": f1["id"], "fighter_b_id": f_hw["id"]}).status_code == 409

        res1 = client.post("/fights/simulate", json={"fighter_a_id": f1["id"], "fighter_b_id": f2["id"], "seed": 123})
        res2 = client.post("/fights/simulate", json={"fighter_a_id": f1["id"], "fighter_b_id": f2["id"], "seed": 123})
        assert res1.status_code == 201
        assert res2.status_code == 201
        assert res1.json()["winner_id"] == res2.json()["winner_id"]
        assert res1.json()["summary_log"] == res2.json()["summary_log"]
    finally:
        app.dependency_overrides.clear()