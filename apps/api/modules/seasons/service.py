from sqlalchemy import select
from sqlalchemy.orm import Session
from apps.api.modules.fighters.models import WEIGHT_CLASSES
from apps.api.modules.seasons.models import Season

class InvalidWeightClassError(Exception):
    pass

class DuplicateSeasonError(Exception):
    pass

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
    db.commit()
    db.refresh(season)
    return season

def list_seasons(db: Session, weight_class: str | None = None) -> list[Season]:
    stmt = select(Season).order_by(Season.id.desc())
    if weight_class is not None:
        stmt = stmt.where(Season.weight_class == weight_class.strip().upper())
    return list(db.scalars(stmt).all())