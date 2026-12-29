from apps.api.modules.auth.audit import record_audit_log
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from apps.api.modules.fighters.models import WEIGHT_CLASSES, Fighter
from apps.api.modules.seasons.models import Season, SeasonEntry, SeasonFightSettlement


class InvalidWeightClassError(Exception):
    pass


class DuplicateSeasonError(Exception):
    pass


class SeasonNotFoundError(Exception):
    pass


class FighterNotFoundError(Exception):
    pass


class EntryOwnershipError(Exception):
    pass


class InvalidEntryError(Exception):
    pass


class DuplicateEntryError(Exception):
    pass


class InvalidOutcomeError(Exception):
    pass


def _is_sqlite_bind(db: Session) -> bool:
    bind = db.get_bind()
    return bool(bind is not None and bind.dialect.name == "sqlite")


def create_season(db: Session, name: str, weight_class: str) -> Season:
    normalized_class = weight_class.strip().upper()
    if normalized_class not in WEIGHT_CLASSES:
        raise InvalidWeightClassError("Invalid weight class")
    normalized_name = name.strip()
    exists = db.scalar(select(Season.id).where(Season.name == normalized_name))
    if exists is not None:
        raise DuplicateSeasonError("Season name already exists")
    season = Season(name=normalized_name, weight_class=normalized_class, status="ACTIVE")
    db.add(season)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateSeasonError("Season name already exists") from exc
    db.refresh(season)
    record_audit_log(db, player_id=None, action="SEASON_CREATED", detail={"season_id": getattr(season, "id", None)})
    return season


def list_seasons(db: Session, weight_class: str | None = None) -> list[Season]:
    stmt = select(Season).order_by(Season.id.desc())
    if weight_class is not None:
        stmt = stmt.where(Season.weight_class == weight_class.strip().upper())
    return list(db.scalars(stmt).all())


def enroll_fighter(db: Session, actor_account_id: int, season_id: int, fighter_id: int) -> SeasonEntry:
    season = db.get(Season, season_id)
    if season is None:
        raise SeasonNotFoundError("Season not found")
    fighter = db.get(Fighter, fighter_id)
    if fighter is None:
        raise FighterNotFoundError("Fighter not found")
    if fighter.account_id != actor_account_id:
        raise EntryOwnershipError("Authenticated account does not own fighter")
    if fighter.weight_class != season.weight_class:
        raise InvalidEntryError("Fighter weight class does not match season")

    existing = db.scalar(
        select(SeasonEntry.id).where(
            SeasonEntry.season_id == season_id,
            SeasonEntry.fighter_id == fighter_id,
        )
    )
    if existing is not None:
        raise DuplicateEntryError("Fighter already enrolled in season")

    entry = SeasonEntry(season_id=season_id, fighter_id=fighter_id)
    db.add(entry)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateEntryError("Fighter already enrolled in season") from exc
    db.refresh(entry)
    return entry


def list_standings(db: Session, season_id: int) -> list[SeasonEntry]:
    season = db.get(Season, season_id)
    if season is None:
        raise SeasonNotFoundError("Season not found")
    stmt = (
        select(SeasonEntry)
        .where(SeasonEntry.season_id == season_id)
        .order_by(
            SeasonEntry.points.desc(),
            SeasonEntry.wins.desc(),
            SeasonEntry.draws.desc(),
            SeasonEntry.fighter_id.asc(),
        )
    )
    return list(db.scalars(stmt).all())


def record_season_fight_result(
    db: Session,
    season_id: int,
    fighter_id: int,
    outcome: str,
    fight_id: int | None = None,
    commit: bool = True,
) -> SeasonEntry | None:
    normalized = outcome.strip().upper()
    if normalized not in {"WIN", "DRAW", "LOSS"}:
        raise InvalidOutcomeError("Invalid fight outcome")

    entry_stmt = select(SeasonEntry).where(
        SeasonEntry.season_id == season_id,
        SeasonEntry.fighter_id == fighter_id,
    )
    if not _is_sqlite_bind(db):
        entry_stmt = entry_stmt.with_for_update()

    entry = db.scalar(entry_stmt)
    if entry is None:
        return None

    if fight_id is not None:
        settlement_stmt = select(SeasonFightSettlement.id).where(
            SeasonFightSettlement.season_id == season_id,
            SeasonFightSettlement.fight_id == fight_id,
        )
        if not _is_sqlite_bind(db):
            settlement_stmt = settlement_stmt.with_for_update()
        existing_settlement = db.scalar(settlement_stmt)
        if existing_settlement is not None:
            return entry

    if normalized == "WIN":
        entry.wins += 1
        entry.points += 3
    elif normalized == "DRAW":
        entry.draws += 1
        entry.points += 1
    else:
        entry.losses += 1

    if fight_id is not None:
        db.add(
            SeasonFightSettlement(
                season_id=season_id,
                fight_id=fight_id,
                fighter_id=fighter_id,
                outcome=normalized,
            )
        )

    try:
        if commit:
            db.commit()
            db.refresh(entry)
        else:
            db.flush()
    except IntegrityError:
        db.rollback()
        if fight_id is not None:
            return db.scalar(
                select(SeasonEntry).where(
                    SeasonEntry.season_id == season_id,
                    SeasonEntry.fighter_id == fighter_id,
                )
            )
        raise
    return entry
