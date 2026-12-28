from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from apps.api.db import Base, get_db
from apps.api.main import app
from apps.api.modules.auth.rate_limit import login_rate_limiter

def test_seasons_create_list_and_validation():
    login_rate_limiter.reset()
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
        p1 = client.post("/auth/players").json()
        acc = client.post(
            "/auth/accounts/register",
            json={"player_id": p1["id"], "username": "season_admin", "email": "sa@example.com", "password": "SecretPass123!"},
        )
        assert acc.status_code == 201, acc.text
        login = client.post("/auth/login", json={"identifier": "sa@example.com", "password": "SecretPass123!"})
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        bad = client.post("/seasons", headers=headers, json={"name": "Bad Season", "weight_class": "INVALID"})
        assert bad.status_code == 400

        created = client.post("/seasons", headers=headers, json={"name": "Season 1 MW", "weight_class": "mw"})
        assert created.status_code == 201, created.text
        assert created.json()["weight_class"] == "MW"
        assert created.json()["status"] == "ACTIVE"

        dup = client.post("/seasons", headers=headers, json={"name": "Season 1 MW", "weight_class": "MW"})
        assert dup.status_code == 409

        listed = client.get("/seasons", params={"weight_class": "MW"})
        assert listed.status_code == 200
        assert len(listed.json()) == 1
    finally:
        login_rate_limiter.reset()
        app.dependency_overrides.clear()