import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from apps.api.db import Base
from apps.api.modules.auth.models import Account, Player
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.engine.adapter import simulate_fight_v2
from apps.api.modules.fights.service import simulate_fight


def _make_db():
    from sqlalchemy.pool import StaticPool

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=True)
    return SessionFactory()


def test_simulate_fight_v2_logs_version_and_is_deterministic():
    kw = dict(
        seed=77,
        fighter_a_id="1",
        fighter_b_id="2",
        skill_a=100.0,
        skill_b=100.0,
        total_rounds=3,
    )
    r1 = simulate_fight_v2(**kw)
    r2 = simulate_fight_v2(**kw)
    assert r1 == r2

    with _make_db() as db:
        p1, p2 = Player(), Player()
        db.add_all([p1, p2])
        db.flush()
        a1 = Account(player_id=p1.id, username="v2_one", email="v2_1@example.com", password_hash="x")
        a2 = Account(player_id=p2.id, username="v2_two", email="v2_2@example.com", password_hash="x")
        db.add_all([a1, a2])
        db.flush()
        f1 = Fighter(account_id=a1.id, ring_name="V2 One", gender="MALE", weight_class="M_MW", stance="ORTHODOX")
        f2 = Fighter(account_id=a2.id, ring_name="V2 Two", gender="MALE", weight_class="M_MW", stance="SOUTHPAW")
        db.add_all([f1, f2])
        db.flush()

        fight = simulate_fight(db, f1.id, f2.id, seed=77, rounds=3, engine_version="v2")
        payload = json.loads(fight.summary_log)
        assert payload["engine_version"] == "v2"
        assert isinstance(payload["events"], list)
        assert fight.method == r1["method"]


def test_simulate_fight_rejects_unsupported_engine_version():
    with _make_db() as db:
        p1, p2 = Player(), Player()
        db.add_all([p1, p2])
        db.flush()
        a1 = Account(player_id=p1.id, username="v99_one", email="v99_1@example.com", password_hash="x")
        a2 = Account(player_id=p2.id, username="v99_two", email="v99_2@example.com", password_hash="x")
        db.add_all([a1, a2])
        db.flush()
        f1 = Fighter(account_id=a1.id, ring_name="V99 One", gender="MALE", weight_class="M_MW", stance="ORTHODOX")
        f2 = Fighter(account_id=a2.id, ring_name="V99 Two", gender="MALE", weight_class="M_MW", stance="SOUTHPAW")
        db.add_all([f1, f2])
        db.flush()

        with pytest.raises(ValueError):
            simulate_fight(db, f1.id, f2.id, seed=77, rounds=3, engine_version="v99")


def test_simulate_endpoint_engine_version_contract(tmp_path):
    from fastapi.testclient import TestClient
    from apps.api.db import get_db
    from apps.api.main import app
    from apps.api.modules.auth.router import get_current_account

    db_path = tmp_path / "test_fights.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=True)

    with SessionFactory() as db:
        p1, p2 = Player(), Player()
        db.add_all([p1, p2])
        db.flush()
        a1 = Account(player_id=p1.id, username="api_one", email="api_1@example.com", password_hash="x")
        a2 = Account(player_id=p2.id, username="api_two", email="api_2@example.com", password_hash="x")
        db.add_all([a1, a2])
        db.flush()
        f1 = Fighter(account_id=a1.id, ring_name="API One", gender="MALE", weight_class="M_MW", stance="ORTHODOX")
        f2 = Fighter(account_id=a2.id, ring_name="API Two", gender="MALE", weight_class="M_MW", stance="SOUTHPAW")
        db.add_all([f1, f2])
        db.commit()
        f1_id, f2_id = f1.id, f2.id

    def override_get_db():
        with SessionFactory() as session:
            yield session

    def override_current_account():
        with SessionFactory() as session:
            return session.query(Account).filter(Account.username == "api_one").one()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_account] = override_current_account
    try:
        client = TestClient(app)

        res_default = client.post(
            "/fights/simulate",
            json={"fighter_a_id": f1_id, "fighter_b_id": f2_id, "seed": 77, "rounds": 3},
        )
        assert res_default.status_code == 201
        assert res_default.json()["engine_version"] == "1.0.0-1d"

        res_v2 = client.post(
            "/fights/simulate",
            json={
                "fighter_a_id": f1_id,
                "fighter_b_id": f2_id,
                "seed": 77,
                "rounds": 3,
                "engine_version": "v2",
            },
        )
        assert res_v2.status_code == 201
        assert res_v2.json()["engine_version"] == "v2"

        res_invalid = client.post(
            "/fights/simulate",
            json={
                "fighter_a_id": f1_id,
                "fighter_b_id": f2_id,
                "seed": 77,
                "rounds": 3,
                "engine_version": "v99",
            },
        )
        assert res_invalid.status_code == 422
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_v2_settlement_summary_payload_preserves_stats_events_and_deltas(tmp_path):
    import json
    from unittest.mock import patch
    from apps.api.modules.fights import settlement

    db_path = tmp_path / "test_v2_summary.db"
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=True)

    with SessionFactory() as db:
        p1, p2 = Player(), Player()
        db.add_all([p1, p2])
        db.flush()
        a1 = Account(player_id=p1.id, username="v2_one", email="v2_1@example.com", password_hash="x")
        a2 = Account(player_id=p2.id, username="v2_two", email="v2_2@example.com", password_hash="x")
        db.add_all([a1, a2])
        db.flush()
        f1 = Fighter(account_id=a1.id, ring_name="V2 One", gender="MALE", weight_class="M_MW", stance="ORTHODOX")
        f2 = Fighter(account_id=a2.id, ring_name="V2 Two", gender="MALE", weight_class="M_MW", stance="SOUTHPAW")
        db.add_all([f1, f2])
        db.commit()
        f1_id, f2_id = f1.id, f2.id

        fake_v2_res = {
            "winner_id": str(f1_id),
            "method": "DECISION_UNANIMOUS",
            "round_ended": 3,
            "second_ended": 180,
            "round_scores": [{"round": 1, "a": 10, "b": 9}],
            "fighter_stats": {
                str(f1_id): {"strikes_landed": 42},
                str(f2_id): {"strikes_landed": 31},
            },
            "events": ["jab", {"type": "kd", "round": 2}],
            "physiology_deltas": {
                str(f1_id): {
                    "stamina_current": 80.0,
                    "fatigue_delta": 10.0,
                    "conditioning_delta": 0.5,
                    "exp_gain": 25,
                    "new_injuries": [{"body_part": "HEAD", "severity": 2}],
                }
            },
        }

        with patch.object(settlement, "simulate_fight_v2", return_value=fake_v2_res, create=True):
            fight = settlement.settle_fight(
                db,
                fighter_a_id=f1_id,
                fighter_b_id=f2_id,
                seed=123,
                rounds=3,
                engine_version="v2",
            )

        payload = json.loads(fight.summary_log)
        assert payload["engine_version"] == "v2"
        assert payload["stats"][str(f1_id)]["strikes_landed"] == 42
        assert payload["events"][0] == {"event": "jab"}
        assert payload["events"][1]["type"] == "kd"

def test_challenge_accept_supports_v2_engine_version(monkeypatch):
    import json
    from unittest.mock import patch
    from apps.api.modules.challenges import service as challenge_service
    from apps.api.modules.fights import settlement

    captured = {}

    class DummyChallenge:
        id = 77
        status = "PENDING"
        fight_id = None
        challenger_fighter_id = 10
        challenged_fighter_id = 20
        seed = 321
        rounds = 3

    class DummyFighter:
        def __init__(self, fid, account_id):
            self.id = fid
            self.account_id = account_id

    class DummyFight:
        id = 505
        summary_log = json.dumps({"engine_version": "v2"})

    class DummyDB:
        def get(self, model, pk):
            name = getattr(model, "__name__", "")
            if name == "Challenge" and pk == 77:
                return DummyChallenge()
            if name == "Fighter" and pk == 10:
                return DummyFighter(10, 1)
            if name == "Fighter" and pk == 20:
                return DummyFighter(20, 2)
            return None

        def commit(self):
            captured["committed"] = True

        def rollback(self):
            captured["rolled_back"] = True

        def refresh(self, obj):
            captured["refreshed"] = obj

    def fake_simulate_fight(db, **kwargs):
        captured["sim_kwargs"] = kwargs
        return DummyFight()

    monkeypatch.setattr(challenge_service, "simulate_fight", fake_simulate_fight)
    with patch.object(settlement, "simulate_fight_v2", create=True):
        ch = challenge_service.accept_and_simulate_challenge(
            DummyDB(),
            actor_account_id=2,
            challenge_id=77,
            engine_version="v2",
        )

    assert ch.status == "COMPLETED"
    assert ch.fight_id == 505
    assert captured["sim_kwargs"]["engine_version"] == "v2"
    assert captured["committed"] is True
