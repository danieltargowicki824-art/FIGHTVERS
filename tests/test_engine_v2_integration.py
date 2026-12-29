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
    engine = create_engine("sqlite://")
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
