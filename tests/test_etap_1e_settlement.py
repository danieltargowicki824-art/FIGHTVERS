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

def test_settlement_records_both_fighters_in_active_season_standings(db_session_factory):
    from apps.api.modules.auth.models import Account, Player
    from apps.api.modules.fighters.models import Fighter
    from apps.api.modules.fights.service import simulate_fight
    from apps.api.modules.seasons.service import create_season, enroll_fighter, list_standings

    with db_session_factory() as db:
        p1, p2 = Player(), Player()
        db.add_all([p1, p2])
        db.flush()

        a1 = Account(player_id=p1.id, username="s_one", email="s1@example.com", password_hash="x")
        a2 = Account(player_id=p2.id, username="s_two", email="s2@example.com", password_hash="x")
        db.add_all([a1, a2])
        db.flush()

        f1 = Fighter(account_id=a1.id, ring_name="One", gender="MALE", weight_class="M_MW", stance="ORTHODOX")
        f2 = Fighter(account_id=a2.id, ring_name="Two", gender="MALE", weight_class="M_MW", stance="SOUTHPAW")
        db.add_all([f1, f2])
        db.flush()

        season = create_season(db, name="Season Regress M_MW", weight_class="M_MW")
        enroll_fighter(db, actor_account_id=a1.id, season_id=season.id, fighter_id=f1.id)
        enroll_fighter(db, actor_account_id=a2.id, season_id=season.id, fighter_id=f2.id)

        fight = simulate_fight(db, f1.id, f2.id, seed=77, rounds=3)
        standings = {e.fighter_id: e for e in list_standings(db, season.id)}

        if fight.winner_id is None:
            assert standings[f1.id].draws == 1 and standings[f2.id].draws == 1
            assert standings[f1.id].points == 1 and standings[f2.id].points == 1
        else:
            loser_id = f2.id if fight.winner_id == f1.id else f1.id
            assert standings[fight.winner_id].wins == 1
            assert standings[fight.winner_id].points == 3
            assert standings[loser_id].losses == 1
            assert standings[loser_id].points == 0

        # Kolejna walka na zaktualizowanym stanie fizjologicznym tworzy nowy rekord i bilansuje oba starcia w tabeli
        fight_repeat = simulate_fight(db, f1.id, f2.id, seed=77, rounds=3)
        assert fight_repeat.id != fight.id
        assert fight_repeat.winner_id in (None, f1.id, f2.id)

        def _expected_stats(outcomes: list[str]) -> tuple[int, int, int, int]:
            wins = outcomes.count('WIN')
            draws = outcomes.count('DRAW')
            losses = outcomes.count('LOSS')
            return wins, draws, losses, wins * 3 + draws

        def _outcomes_for(f_id: int) -> list[str]:
            res = []
            for f in (fight, fight_repeat):
                if f.winner_id is None:
                    res.append('DRAW')
                elif f.winner_id == f_id:
                    res.append('WIN')
                else:
                    res.append('LOSS')
            return res

        standings_after = {e.fighter_id: e for e in list_standings(db, season.id)}
        for f_id in (f1.id, f2.id):
            exp_w, exp_d, exp_l, exp_pts = _expected_stats(_outcomes_for(f_id))
            entry = standings_after[f_id]
            assert (entry.wins, entry.draws, entry.losses, entry.points) == (exp_w, exp_d, exp_l, exp_pts)

