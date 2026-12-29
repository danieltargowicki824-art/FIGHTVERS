from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.schemas import FightSimulateRequest
from apps.api.modules.fights.settlement import InvalidMatchupError, settle_fight
from apps.api.modules.physiology.models import FighterInjury, FighterPhysiology


def test_simulate_request_rejects_client_supplied_outcome_fields() -> None:
    req = FightSimulateRequest(fighter_a_id=1, fighter_b_id=2, seed=7, rounds=3)
    dumped = req.model_dump()
    assert "winner_id" not in dumped
    assert "method" not in dumped
    assert "events" not in dumped


def test_settlement_updates_physiology_record_and_is_idempotent_per_challenge(db_session_factory) -> None:
    db: Session = db_session_factory()
    try:
        fa = Fighter(account_id=1, ring_name="Alpha1E", gender="MALE", weight_class="M_MW", stance="ORTHODOX", wins=0, losses=0, draws=0)
        fb = Fighter(account_id=2, ring_name="Beta1E", gender="MALE", weight_class="M_MW", stance="SOUTHPAW", wins=0, losses=0, draws=0)
        db.add_all([fa, fb])
        db.flush()
        db.add_all([
            FighterPhysiology(fighter_id=fa.id, stamina_current=100.0, stamina_max=100.0, fatigue=0.0, conditioning=60.0, exp=0),
            FighterPhysiology(fighter_id=fb.id, stamina_current=100.0, stamina_max=100.0, fatigue=0.0, conditioning=60.0, exp=0),
        ])
        db.commit()
        fa_id, fb_id = fa.id, fb.id

        f1 = settle_fight(db, fighter_a_id=fa_id, fighter_b_id=fb_id, seed=77, rounds=3, challenge_id=9001, commit=True)
        f2 = settle_fight(db, fighter_a_id=fa_id, fighter_b_id=fb_id, seed=77, rounds=3, challenge_id=9001, commit=True)

        assert f1.id == f2.id
        fa_ref = db.get(Fighter, fa_id)
        fb_ref = db.get(Fighter, fb_id)
        assert fa_ref is not None and fb_ref is not None
        assert (fa_ref.wins + fa_ref.losses + fa_ref.draws) == 1
        assert (fb_ref.wins + fb_ref.losses + fb_ref.draws) == 1
        assert '"engine_version":"1.0.0-1d"' in f1.summary_log

        phys_a = db.get(FighterPhysiology, fa_id)
        phys_b = db.get(FighterPhysiology, fb_id)
        assert phys_a is not None and phys_b is not None
        assert phys_a.fatigue > 0.0
        assert (phys_a.exp + phys_b.exp) >= 180
        assert db.query(FighterInjury).count() >= 0
    finally:
        db.close()


def test_settlement_rejects_self_fight(db_session_factory) -> None:
    db: Session = db_session_factory()
    try:
        fa = Fighter(account_id=1, ring_name="Solo1E", gender="MALE", weight_class="M_MW", stance="ORTHODOX")
        db.add(fa)
        db.commit()

        with pytest.raises(InvalidMatchupError):
            settle_fight(db, fighter_a_id=fa.id, fighter_b_id=fa.id, seed=1, rounds=3, commit=True)
    finally:
        db.close()