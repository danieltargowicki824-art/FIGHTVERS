from datetime import datetime, timedelta, timezone
import uuid

from apps.api.db import Base, SessionLocal, engine
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.physiology.models import TRAINING_PROFILES, FighterPhysiology, TrainingSession
from apps.api.modules.training.service import complete_training_session


def _build_minimal_fighter() -> Fighter:
    nonce = uuid.uuid4().hex[:8]
    kwargs: dict[str, object] = {}
    for col in Fighter.__table__.columns:
        if col.primary_key:
            continue
        if col.nullable or col.default is not None or col.server_default is not None:
            continue
        col_type = str(col.type).upper()
        if "INT" in col_type:
            kwargs[col.name] = 1
        elif "FLOAT" in col_type or "REAL" in col_type or "NUMERIC" in col_type:
            kwargs[col.name] = 1.0
        elif "BOOL" in col_type:
            kwargs[col.name] = False
        else:
            kwargs[col.name] = f"test-{col.name}-{nonce}"
    return Fighter(**kwargs)


def test_complete_training_updates_physiology_and_is_idempotent() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        fighter = _build_minimal_fighter()
        db.add(fighter)
        db.flush()

        nonce = uuid.uuid4().hex[:8]
        profile = TRAINING_PROFILES["TECHNICAL"]
        duration_s = int(profile["duration_s"])
        now = datetime.now(timezone.utc)

        physiology = FighterPhysiology(
            fighter_id=fighter.id,
            fatigue=10.0,
            exp=100,
            technical_skill=12.0,
        )
        db.add(physiology)

        session = TrainingSession(
            fighter_id=fighter.id,
            training_type="TECHNICAL",
            status="IN_PROGRESS",
            started_at=now,
            ends_at=now + timedelta(seconds=duration_s),
            duration_seconds=duration_s,
            stamina_cost=float(profile.get("stamina_cost", 15.0)),
            fatigue_delta=float(profile.get("fatigue", 10.0)),
            exp_gain=int(profile.get("exp", 50)),
            idempotency_key=f"train-phys-{nonce}",
        )
        db.add(session)
        db.commit()
        db.refresh(session)

        first = complete_training_session(db, session.id)
        second = complete_training_session(db, session.id)

        assert first.status == "COMPLETED"
        assert second.id == first.id
        assert second.status == "COMPLETED"

        db.refresh(physiology)
        assert physiology.exp == 100 + int(profile["exp"])
        assert physiology.fatigue == min(100.0, 10.0 + float(profile["fatigue"]))
        assert physiology.technical_skill == 12.0 + float(profile["skill_gain"])
    finally:
        db.close()