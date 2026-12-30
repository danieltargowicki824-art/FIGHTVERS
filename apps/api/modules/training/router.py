from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from apps.api.db import get_db
from apps.api.modules.physiology.models import TRAINING_PROFILES, FighterPhysiology, TrainingSession
from .schemas import StartTrainingRequest, TrainingProfileResponse, TrainingSessionResponse
from .service import complete_training_session

router = APIRouter(prefix="/training", tags=["training"])


@router.get("/profiles", response_model=list[TrainingProfileResponse])
def list_training_profiles() -> list[TrainingProfileResponse]:
    return [
        TrainingProfileResponse(training_type=key, **profile)
        for key, profile in TRAINING_PROFILES.items()
    ]


@router.get("/sessions", response_model=list[TrainingSessionResponse])
def list_training_sessions(
    fighter_id: int | None = Query(default=None, gt=0),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[TrainingSessionResponse]:
    query = db.query(TrainingSession)
    if fighter_id is not None:
        query = query.filter_by(fighter_id=fighter_id)
    if status_filter is not None:
        query = query.filter_by(status=status_filter)
    sessions = query.order_by(TrainingSession.id.desc()).all()
    return [TrainingSessionResponse.model_validate(s, from_attributes=True) for s in sessions]


@router.post("/sessions", response_model=TrainingSessionResponse, status_code=status.HTTP_201_CREATED)
def create_training_session(
    payload: StartTrainingRequest,
    db: Session = Depends(get_db),
) -> TrainingSessionResponse:
    physiology = db.query(FighterPhysiology).filter_by(fighter_id=payload.fighter_id).first()
    if physiology is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fighter physiology not found")

    if payload.idempotency_key and hasattr(TrainingSession, "idempotency_key"):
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
    if payload.idempotency_key and hasattr(TrainingSession, "idempotency_key"):
        setattr(session, "idempotency_key", payload.idempotency_key)

    db.add(session)
    db.commit()
    db.refresh(session)
    return TrainingSessionResponse.model_validate(session, from_attributes=True)


@router.post("/sessions/{session_id}/complete", response_model=TrainingSessionResponse)
def complete_training_session_endpoint(
    session_id: int,
    db: Session = Depends(get_db),
) -> TrainingSessionResponse:
    session = complete_training_session(db=db, session_id=session_id)
    return TrainingSessionResponse.model_validate(session, from_attributes=True)