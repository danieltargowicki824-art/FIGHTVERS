import pytest
from sqlalchemy import select
from apps.api.modules.challenges import service as challenges_service
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.models import Fight
from apps.api.modules.seasons.models import Season, SeasonEntry
from apps.api.modules.seasons.service import record_season_fight_result


def test_record_season_fight_result_is_idempotent(db_session_factory) -> None:
    db = db_session_factory()
    try:
        season = Season(name="Regresja 2026", weight_class="LIGHTWEIGHT", status="ACTIVE")
        db.add(season)
        db.flush()

        f1 = Fighter(account_id=1, ring_name="Alpha", weight_class="LIGHTWEIGHT", stance="ORTHODOX")
        f2 = Fighter(account_id=2, ring_name="Beta", weight_class="LIGHTWEIGHT", stance="SOUTHPAW")
        db.add_all([f1, f2])
        db.flush()

        entry = SeasonEntry(season_id=season.id, fighter_id=f1.id)
        db.add(entry)
        db.commit()

        record_season_fight_result(db, season.id, f1.id, "WIN", fight_id=999, commit=True)
        record_season_fight_result(db, season.id, f1.id, "WIN", fight_id=999, commit=True)

        refreshed = db.scalar(
            select(SeasonEntry).where(SeasonEntry.season_id == season.id, SeasonEntry.fighter_id == f1.id)
        )
        assert refreshed is not None
        assert refreshed.wins == 1
        assert refreshed.points == 3
    finally:
        db.close()


def test_accept_challenge_rolls_back_fight_on_failure(monkeypatch, db_session_factory) -> None:
    db = db_session_factory()
    try:
        f1 = Fighter(account_id=10, ring_name="Challenger", weight_class="WELTERWEIGHT", stance="ORTHODOX")
        f2 = Fighter(account_id=20, ring_name="Defender", weight_class="WELTERWEIGHT", stance="ORTHODOX")
        db.add_all([f1, f2])
        db.commit()

        challenge = challenges_service.create_challenge(
            db,
            actor_account_id=10,
            challenger_fighter_id=f1.id,
            challenged_fighter_id=f2.id,
        )

        def _boom(*_args, **_kwargs):
            raise RuntimeError("simulated settlement failure")

        monkeypatch.setattr(challenges_service, "simulate_fight", _boom)

        with pytest.raises(RuntimeError, match="simulated settlement failure"):
            challenges_service.accept_and_simulate_challenge(db, actor_account_id=20, challenge_id=challenge.id)

        fights_count = len(db.scalars(select(Fight)).all())
        assert fights_count == 0
        refreshed_challenge = db.get(type(challenge), challenge.id)
        assert refreshed_challenge is not None
        assert refreshed_challenge.status == "PENDING"
    finally:
        db.close()
