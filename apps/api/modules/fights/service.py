import hashlib
from sqlalchemy import select
from sqlalchemy.orm import Session
from apps.api.modules.auth.models import Account, AuditLog
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.models import Fight
from apps.api.modules.seasons.models import Season, SeasonEntry
from apps.api.modules.seasons.service import record_season_fight_result


class FighterNotFoundError(Exception):
    pass


class InvalidMatchupError(Exception):
    pass


class FighterOwnershipError(Exception):
    pass


def _stance_bonus(stance_a: str, stance_b: str) -> int:
    if stance_a == "ORTHODOX" and stance_b == "SOUTHPAW":
        return 2
    if stance_a == "SOUTHPAW" and stance_b == "ORTHODOX":
        return -2
    return 0


def simulate_fight(
    db: Session,
    fighter_a_id: int,
    fighter_b_id: int,
    seed: int = 42,
    rounds: int = 3,
    actor_account_id: int | None = None,
    commit: bool = True,
) -> Fight:
    if fighter_a_id == fighter_b_id:
        raise InvalidMatchupError("Fighter cannot fight themselves")

    fighter_a = db.get(Fighter, fighter_a_id)
    fighter_b = db.get(Fighter, fighter_b_id)
    if fighter_a is None or fighter_b is None:
        raise FighterNotFoundError("One or both fighters not found")

    if actor_account_id is not None and fighter_a.account_id != actor_account_id:
        raise FighterOwnershipError("Authenticated account does not own fighter_a")

    if fighter_a.weight_class != fighter_b.weight_class:
        raise InvalidMatchupError("Fighters must be in the same weight class")

    score_a = 0
    score_b = 0
    lines: list[str] = []

    for r in range(1, rounds + 1):
        digest = hashlib.sha256(f"{seed}:{fighter_a.id}:{fighter_b.id}:{r}".encode("utf-8")).digest()
        swing = (digest[0] % 11) - 5
        bonus = _stance_bonus(fighter_a.stance, fighter_b.stance)
        delta = swing + bonus

        if delta >= 2:
            score_a += 10
            score_b += 9
            lines.append(f"R{r}: {fighter_a.ring_name} controls exchanges (10-9).")
        elif delta <= -2:
            score_a += 9
            score_b += 10
            lines.append(f"R{r}: {fighter_b.ring_name} controls exchanges (9-10).")
        else:
            score_a += 10
            score_b += 10
            lines.append(f"R{r}: Competitive round (10-10).")

    if score_a > score_b:
        winner_id = fighter_a.id
        method = "DECISION"
        fighter_a.wins += 1
        fighter_b.losses += 1
    elif score_b > score_a:
        winner_id = fighter_b.id
        method = "DECISION"
        fighter_b.wins += 1
        fighter_a.losses += 1
    else:
        winner_id = None
        method = "DRAW"
        fighter_a.draws += 1
        fighter_b.draws += 1

    fight = Fight(
        fighter_a_id=fighter_a.id,
        fighter_b_id=fighter_b.id,
        winner_id=winner_id,
        method=method,
        rounds=rounds,
        seed=seed,
        summary_log=" ".join(lines),
    )

    try:
        db.add(fight)
        db.flush()

        acc_a = db.get(Account, fighter_a.account_id)
        acc_b = db.get(Account, fighter_b.account_id)
        if acc_a is not None:
            db.add(AuditLog(player_id=acc_a.player_id, action="FIGHT_SIMULATED", detail=f"fight_id={fight.id},winner_id={winner_id}"))
        if acc_b is not None and (acc_a is None or acc_b.player_id != acc_a.player_id):
            db.add(AuditLog(player_id=acc_b.player_id, action="FIGHT_SIMULATED", detail=f"fight_id={fight.id},winner_id={winner_id}"))

        active_season = db.scalar(
            select(Season)
            .where(Season.weight_class == fighter_a.weight_class, Season.status == "ACTIVE")
            .order_by(Season.id.desc())
        )
        if active_season is not None:
            has_a = db.scalar(select(SeasonEntry.id).where(SeasonEntry.season_id == active_season.id, SeasonEntry.fighter_id == fighter_a.id))
            has_b = db.scalar(select(SeasonEntry.id).where(SeasonEntry.season_id == active_season.id, SeasonEntry.fighter_id == fighter_b.id))
            if has_a is not None and has_b is not None:
                if winner_id == fighter_a.id:
                    outcome_a, outcome_b = "WIN", "LOSS"
                elif winner_id == fighter_b.id:
                    outcome_a, outcome_b = "LOSS", "WIN"
                else:
                    outcome_a, outcome_b = "DRAW", "DRAW"
                record_season_fight_result(db, active_season.id, fighter_a.id, outcome_a, fight_id=fight.id, commit=False)
                record_season_fight_result(db, active_season.id, fighter_b.id, outcome_b, fight_id=fight.id, commit=False)

        if commit:
            db.commit()
            db.refresh(fight)
        else:
            db.flush()
    except Exception:
        db.rollback()
        raise

    return fight


def get_fight(db: Session, fight_id: int) -> Fight | None:
    return db.get(Fight, fight_id)


def list_fighter_fights(db: Session, fighter_id: int) -> list[Fight]:
    stmt = (
        select(Fight)
        .where((Fight.fighter_a_id == fighter_id) | (Fight.fighter_b_id == fighter_id))
        .order_by(Fight.id.desc())
    )
    return list(db.scalars(stmt).all())
