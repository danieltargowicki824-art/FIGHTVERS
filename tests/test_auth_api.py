from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from apps.api.db import Base, get_db
from apps.api.main import app

def test_auth_endpoints_flow():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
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
        p_res = client.post("/auth/players")
        assert p_res.status_code == 201
        player_id = p_res.json()["id"]

        for i in range(3):
            r = client.post(
                "/auth/accounts/register",
                json={
                    "player_id": player_id,
                    "username": f"api_fighter_{i}",
                    "email": f"api{i}@example.com",
                    "password": "SecretPass123!",
                },
            )
            assert r.status_code == 201
            assert "password_hash" not in r.json()

        limit_res = client.post(
            "/auth/accounts/register",
            json={
                "player_id": player_id,
                "username": "api_fighter_3",
                "email": "api3@example.com",
                "password": "SecretPass123!",
            },
        )
        assert limit_res.status_code == 409

        ok_login = client.post(
            "/auth/login",
            json={"identifier": "api0@example.com", "password": "SecretPass123!"},
        )
        assert ok_login.status_code == 200
        assert ok_login.json()["player_id"] == player_id

        bad_login = client.post(
            "/auth/login",
            json={"identifier": "api0@example.com", "password": "WrongPassword!"},
        )
        assert bad_login.status_code == 401
    finally:
        app.dependency_overrides.clear()