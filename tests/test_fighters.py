from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from apps.api.db import Base, get_db
from apps.api.main import app

def test_fighter_creation_and_constraints():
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
        no_acc = client.post("/fighters", json={"account_id": 999, "ring_name": "Ghost", "weight_class": "MW"})
        assert no_acc.status_code == 404

        p = client.post("/auth/players").json()
        acc = client.post(
            "/auth/accounts/register",
            json={"player_id": p["id"], "username": "mgr1", "email": "mgr1@example.com", "password": "SecretPass123!"},
        ).json()

        ok = client.post("/fighters", json={"account_id": acc["id"], "ring_name": "Iron Wolf", "weight_class": "MW"})
        assert ok.status_code == 201
        assert ok.json()["wins"] == 0

        dup = client.post("/fighters", json={"account_id": acc["id"], "ring_name": "Iron Wolf", "weight_class": "LW"})
        assert dup.status_code == 409
    finally:
        app.dependency_overrides.clear()