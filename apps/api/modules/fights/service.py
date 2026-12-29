from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.modules.fights.models import Fight
from apps.api.modules.fights.settlement import (
    FighterNotFoundError,
    FighterOwnershipError,
    InvalidMatchupError,
    settle_fight,
)

__all__ = [
    "FighterNotFoundError",
    "FighterOwnershipError",
    "InvalidMatchupError",
    "get_fight",
    "list_fighter_fights",
    "simulate_fight",
]


def simulate_fight(
    db: Session,
    fighter_a_id: int,
    fighter_b_id: int,
    seed: int = 42,
    rounds: int = 3,
    actor_account_id: int | None = None,
    commit: bool = True,
    engine_version: str = "v1",
) -> Fight:
    normalized_version = engine_version.strip().lower()
    if normalized_version not in {"v1", "v2"}:
        raise ValueError(f"Unsupported engine_version: {engine_version!r}")
    return settle_fight(
        db,
        fighter_a_id=fighter_a_id,
        fighter_b_id=fighter_b_id,
        seed=seed,
        rounds=rounds,
        actor_account_id=actor_account_id,
        commit=commit,
        engine_version=normalized_version,
    )


def get_fight(db: Session, fight_id: int) -> Fight | None:
    return db.get(Fight, fight_id)


def list_fighter_fights(db: Session, fighter_id: int) -> list[Fight]:
    stmt = (
        select(Fight)
        .where((Fight.fighter_a_id == fighter_id) | (Fight.fighter_b_id == fighter_id))
        .order_by(Fight.id.desc())
    )
    return list(db.execute(stmt).scalars().all())
