from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from apps.api.modules.physiology.models import TRAINING_PROFILES, FighterPhysiology, TrainingSession


def complete_training_session(db: Session, session_id: int) -> TrainingSession:
    session = db.query(TrainingSession).filter_by(id=session_id).first()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training session not found")

    if session.status == "COMPLETED":
        return session

    if session.status != "IN_PROGRESS":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot complete session in status {session.status}",
        )

    physiology = db.query(FighterPhysiology).filter_by(fighter_id=session.fighter_id).first()
    if physiology is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fighter physiology not found")

    profile = TRAINING_PROFILES[session.training_type]
    physiology.fatigue = max(0.0, min(100.0, float(physiology.fatigue or 0.0) + float(profile["fatigue"])))
    physiology.exp = int(physiology.exp or 0) + int(profile["exp"])

    skill_name = profile.get("skill")
    skill_gain = float(profile.get("skill_gain") or 0.0)
    if skill_name and hasattr(physiology, skill_name):
        setattr(physiology, skill_name, float(getattr(physiology, skill_name) or 0.0) + skill_gain)

    session.status = "COMPLETED"
    if hasattr(session, "completed_at"):
        setattr(session, "completed_at", datetime.now(timezone.utc))

    db.commit()
    db.refresh(session)
    return session