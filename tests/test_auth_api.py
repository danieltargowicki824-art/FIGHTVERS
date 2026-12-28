from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from apps.api.db import Base, get_db
from apps.api.main import app
from apps.api.modules.auth.rate_limit import login_rate_limiter

def test_auth_register_login_and_rate_limit():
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
        app.dependency_overrides.clear()