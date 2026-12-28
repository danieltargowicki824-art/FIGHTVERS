from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from apps.api.db import Base, get_db
from apps.api.main import app
from apps.api.modules.auth.rate_limit import login_rate_limiter

def _login_headers(client: TestClient, identifier: str, password: str) -> dict[str, str]:
    res = client.post("/auth/login", json={"identifier": identifier, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_challenge_lifecycle_and_ownership():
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
        p2 = client.post("/auth/players").json()

        acc1 = client.post(
            "/auth/accounts/register",
            json={"player_id": p1["id"], "username": "ch_one", "email": "c1@example.com", "password": "SecretPass123!"},
        )
        assert acc1.status_code == 201, acc1.text
        acc1_data = acc1.json()

        acc2 = client.post(
            "/auth/accounts/register",
            json={"player_id": p2["id"], "username": "ch_two", "email": "c2@example.com", "password": "SecretPass123!"},
        )
        assert acc2.status_code == 201, acc2.text
        acc2_data = acc2.json()

        h1 = _login_headers(client, "c1@example.com", "SecretPass123!")
        h2 = _login_headers(client, "c2@example.com", "SecretPass123!")

        f1 = client.post("/fighters", headers=h1, json={"account_id": acc1_data["id"], "ring_name": "Alpha", "weight_class": "MW"})
        assert f1.status_code == 201, f1.text
        f1_data = f1.json()

        f2 = client.post("/fighters", headers=h2, json={"account_id": acc2_data["id"], "ring_name": "Beta", "weight_class": "MW"})
        assert f2.status_code == 201, f2.text
        f2_data = f2.json()

        forbidden_create = client.post("/challenges", headers=h2, json={"challenger_fighter_id": f1_data["id"], "challenged_fighter_id": f2_data["id"]})
        assert forbidden_create.status_code == 403

        ch = client.post("/challenges", headers=h1, json={"challenger_fighter_id": f1_data["id"], "challenged_fighter_id": f2_data["id"], "seed": 77, "rounds": 3})
        assert ch.status_code == 201, ch.text
        ch_id = ch.json()["id"]

        forbidden_accept = client.post(f"/challenges/{ch_id}/accept", headers=h1)
        assert forbidden_accept.status_code == 403

        accepted = client.post(f"/challenges/{ch_id}/accept", headers=h2)
        assert accepted.status_code == 200, accepted.text
        assert accepted.json()["status"] == "COMPLETED"
        assert accepted.json()["fight_id"] is not None
    finally:
        login_rate_limiter.reset()
        app.dependency_overrides.clear()