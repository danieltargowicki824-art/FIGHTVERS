from sqlalchemy import select
from sqlalchemy.orm import Session
from apps.api.modules.auth.models import Account, AuditLog
from apps.api.modules.fighters.models import WEIGHT_CLASSES, Fighter

class AccountNotFoundError(Exception):
    pass

class DuplicateFighterNameError(Exception):
    pass

class InvalidWeightClassError(Exception):
    pass

def create_fighter(db: Session, account_id: int, ring_name: str, weight_class: str, stance: str = "ORTHODOX") -> Fighter:
    account = db.get(Account, account_id)
    if account is None:
        raise AccountNotFoundError("Account not found")

    normalized_class = weight_class.strip().upper()
    if normalized_class not in WEIGHT_CLASSES:
        raise InvalidWeightClassError("Invalid weight class")

    normalized_name = ring_name.strip()
    exists = db.scalar(select(Fighter.id).where(Fighter.ring_name == normalized_name))
    if exists is not None:
        raise DuplicateFighterNameError("Fighter ring_name already exists")

    fighter = Fighter(
        account_id=account_id,
        ring_name=normalized_name,
        weight_class=normalized_class,
        stance=stance.strip().upper(),
    )
    db.add(fighter)
    db.add(AuditLog(player_id=account.player_id, action="FIGHTER_CREATED", detail=f"account_id={account_id},ring_name={normalized_name}"))
    db.commit()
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