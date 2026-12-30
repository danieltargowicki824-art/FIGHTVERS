import json

from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.settlement import settle_fight
from apps.api.modules.physiology.models import FighterPhysiology


def test_settlement_result_exposes_physiology_deltas_contract(db_session_factory) -> None:
    with db_session_factory() as db:
        fa = Fighter(
            account_id=1,
            ring_name="ContractAlpha",
            gender="MALE",
            weight_class="M_MW",
            stance="ORTHODOX",
            wins=0,
            losses=0,
            draws=0,
        )
        fb = Fighter(
            account_id=2,
            ring_name="ContractBeta",
            gender="MALE",
            weight_class="M_MW",
            stance="SOUTHPAW",
            wins=0,
            losses=0,
            draws=0,
        )
        db.add_all([fa, fb])
        db.flush()

        db.add_all(
            [
                FighterPhysiology(fighter_id=fa.id, stamina_current=100.0, stamina_max=100.0, fatigue=0.0, conditioning=60.0, exp=0),
                FighterPhysiology(fighter_id=fb.id, stamina_current=100.0, stamina_max=100.0, fatigue=0.0, conditioning=60.0, exp=0),
            ]
        )
        db.commit()

        fight = settle_fight(
            db,
            fighter_a_id=fa.id,
            fighter_b_id=fb.id,
            seed=42,
            rounds=3,
            challenge_id=9101,
            commit=True,
        )
        assert fight is not None
        assert fight.summary_log
        summary = json.loads(fight.summary_log)
        deltas = summary.get("physiology_deltas") or {}

        for fighter_id in (fa.id, fb.id):
            key = str(fighter_id)
            assert key in deltas, f"Missing physiology_deltas entry for fighter {fighter_id}"
            entry = deltas[key]
            assert isinstance(entry, dict), f"Expected dict for physiology_deltas[{key}]"
            assert len(entry) > 0, f"Empty physiology_deltas entry for fighter {fighter_id}"
            for field, value in entry.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    assert value == value, f"NaN in physiology_deltas[{key}][{field}]"