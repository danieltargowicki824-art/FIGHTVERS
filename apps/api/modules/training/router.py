from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from apps.api.db import get_db
from apps.api.modules.physiology.models import TRAINING_PROFILES, FighterPhysiology, TrainingSession
from .schemas import StartTrainingRequest, TrainingProfileResponse, TrainingSessionResponse

router = APIRouter(prefix="/training", tags=["training"])


@router.get("/profiles", response_model=list[TrainingProfileResponse])
def list_training_profiles() -> list[TrainingProfileResponse]:
    return [
        TrainingProfileResponse(training_type=key, **profile)
        for key, profile in TRAINING_PROFILES.items()
    ]


@router.post("/sessions", response_model=TrainingSessionResponse, status_code=status.HTTP_201_CREATED)
def create_training_session(
    payload: StartTrainingRequest,
    db: Session = Depends(get_db),
) -> TrainingSessionResponse:
    physiology = db.query(FighterPhysiology).filter_by(fighter_id=payload.fighter_id).first()
    if physiology is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fighter physiology not found")

    if payload.idempotency_key:
        existing = (
            db.query(TrainingSession)
            .filter_by(idempotency_key=payload.idempotency_key)
            .first()
        )
        if existing is not None:
            return TrainingSessionResponse.model_validate(existing, from_attributes=True)

    profile = TRAINING_PROFILES[payload.training_type]
    session = TrainingSession(
        fighter_id=payload.fighter_id,
        training_type=payload.training_type,
        status="IN_PROGRESS",
        duration_seconds=int(profile["duration_s"]),
    )
    if payload.idempotency_key:
        setattr(session, "idempotency_key", payload.idempotency_key)

    db.add(session)
    db.commit()
    db.refresh(session)
    return TrainingSessionResponse.model_validate(session, from_attributes=True)