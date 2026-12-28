from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from apps.api.modules.auth.models import Account, AuditLog
from apps.api.modules.fighters.models import (
    FEMALE_WEIGHT_CLASSES,
    GENDERS,
    MALE_WEIGHT_CLASSES,
    WEIGHT_CLASSES,
    Fighter,
)

class AccountNotFoundError(Exception):
    pass

class DuplicateFighterNameError(Exception):
    pass

class InvalidWeightClassError(Exception):
    pass

class InvalidGenderError(Exception):
    pass

class FighterNotFoundError(Exception):
    pass

class FighterForbiddenError(Exception):
    pass

def _validate_gender_and_weight(gender: str, weight_class: str) -> tuple[str, str]:
    normalized_gender = gender.strip().upper()
    if normalized_gender not in GENDERS:
        raise InvalidGenderError("Invalid gender")

    normalized_class = weight_class.strip().upper()
    allowed = MALE_WEIGHT_CLASSES if normalized_gender == "MALE" else FEMALE_WEIGHT_CLASSES
    if normalized_class not in allowed:
        raise InvalidWeightClassError("Weight class does not match fighter gender")

    return normalized_gender, normalized_class

def create_fighter(
    db: Session,
    account_id: int,
    ring_name: str,
    weight_class: str,
    stance: str = "ORTHODOX",
    gender: str = "MALE",
) -> Fighter:
    account = db.get(Account, account_id)
    if account is None:
        raise AccountNotFoundError("Account not found")

    normalized_gender, normalized_class = _validate_gender_and_weight(gender, weight_class)

    normalized_name = ring_name.strip()
    exists = db.scalar(select(Fighter.id).where(Fighter.ring_name == normalized_name))
    if exists is not None:
        raise DuplicateFighterNameError("Fighter ring_name already exists")

    fighter = Fighter(
        account_id=account_id,
        ring_name=normalized_name,
        gender=normalized_gender,
        weight_class=normalized_class,
        stance=stance.strip().upper(),
    )
    db.add(fighter)
    db.add(
        AuditLog(
            player_id=account.player_id,
            action="FIGHTER_CREATED",
            detail=f"account_id={account_id},gender={normalized_gender},weight_class={normalized_class},ring_name={normalized_name}",
        )
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateFighterNameError("Fighter ring_name already exists") from exc
    db.refresh(fighter)
    return fighter

def update_fighter_profile(
    db: Session,
    fighter_id: int,
    actor_account_id: int,
    *,
    ring_name: str | None = None,
    weight_class: str | None = None,
    stance: str | None = None,
) -> Fighter:
    fighter = db.get(Fighter, fighter_id)
    if fighter is None:
        raise FighterNotFoundError("Fighter not found")
    if fighter.account_id != actor_account_id:
        raise FighterForbiddenError("Cannot edit another account's fighter")

    if ring_name is not None:
        normalized_name = ring_name.strip()
        existing = db.scalar(
            select(Fighter.id).where(Fighter.ring_name == normalized_name, Fighter.id != fighter_id)
        )
        if existing is not None:
            raise DuplicateFighterNameError("Fighter ring_name already exists")
        fighter.ring_name = normalized_name

    if weight_class is not None:
        _, normalized_class = _validate_gender_and_weight(fighter.gender, weight_class)
        fighter.weight_class = normalized_class

    if stance is not None:
        fighter.stance = stance.strip().upper()

    account = db.get(Account, fighter.account_id)
    if account is not None:
        db.add(
            AuditLog(
                player_id=account.player_id,
                action="FIGHTER_UPDATED",
                detail=f"fighter_id={fighter.id},weight_class={fighter.weight_class},stance={fighter.stance}",
            )
        )

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateFighterNameError("Fighter ring_name already exists") from exc
    db.refresh(fighter)
    return fighter

def get_fighter(db: Session, fighter_id: int) -> Fighter | None:
    return db.get(Fighter, fighter_id)

def list_account_fighters(db: Session, account_id: int) -> list[Fighter]:
    stmt = select(Fighter).where(Fighter.account_id == account_id).order_by(Fighter.id.asc())
    return list(db.scalars(stmt).all())

def get_leaderboard(db: Session, weight_class: str | None = None, limit: int = 20) -> list[Fighter]:
    stmt = select(Fighter)
    if weight_class is not None:
        normalized = weight_class.strip().upper()
        if normalized not in WEIGHT_CLASSES:
            raise InvalidWeightClassError("Invalid weight class")
        stmt = stmt.where(Fighter.weight_class == normalized)
    stmt = stmt.order_by(
        Fighter.wins.desc(),
        Fighter.draws.desc(),
        Fighter.losses.asc(),
        Fighter.id.asc(),
    ).limit(limit)
    return list(db.scalars(stmt).all())
