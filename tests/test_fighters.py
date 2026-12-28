from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from apps.api.db import Base, get_db
from apps.api.main import app

def test_fighter_creation_constraints_and_leaderboard():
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
        no_auth = client.post("/fighters", json={"account_id": 999, "ring_name": "Ghost", "weight_class": "MW"})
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

        no_acc = client.post("/fighters", headers=headers1, json={"account_id": 999, "ring_name": "Ghost", "weight_class": "MW"})
        assert no_acc.status_code == 403

        forbidden = client.post("/fighters", headers=headers1, json={"account_id": acc2["id"], "ring_name": "Other", "weight_class": "MW"})
        assert forbidden.status_code == 403

        ok = client.post("/fighters", headers=headers1, json={"account_id": acc1["id"], "ring_name": "Iron Wolf", "weight_class": "MW"})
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

        lb = client.get("/fighters/leaderboard", params={"weight_class": "MW", "limit": 10})
        assert lb.status_code == 200
        assert len(lb.json()) == 1

        bad_lb = client.get("/fighters/leaderboard", params={"weight_class": "INVALID"})
        assert bad_lb.status_code == 400

        dup = client.post("/fighters", headers=headers1, json={"account_id": acc1["id"], "ring_name": "Iron Wolf", "weight_class": "LW"})
        assert dup.status_code == 409
    finally:
        app.dependency_overrides.clear()