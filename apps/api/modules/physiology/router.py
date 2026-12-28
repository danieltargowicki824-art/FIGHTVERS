from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.router import get_current_account
from apps.api.modules.physiology.service import (
    FighterNotFoundError,
    ForbiddenFighterError,
    InjuryNotFoundError,
    InsufficientStaminaError,
    InvalidTrainingTypeError,
    OverlappingSessionError,
    RewardAlreadyClaimedError,
    SessionNotCompletedError,
    SessionNotFoundError,
    apply_stamina_regen,
    claim_training_session,
    get_or_create_physiology,
    rehab_injury,
    start_training_session,
)

router = APIRouter(prefix="/physiology", tags=["physiology"])


class PhysiologyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    fighter_id: int
    stamina_current: float
    stamina_max: float
    bonus_stamina_capacity: float
    fatigue: float
    conditioning: float
    level: int
    exp: int
    technical_skill: float
    strength_skill: float
    speed_skill: float
    endurance_skill: float
    mental_skill: float


class TrainingStartRequest(BaseModel):
    training_type: str
    idempotency_key: str = Field(min_length=3, max_length=128)


class TrainingSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fighter_id: int
    training_type: str
    status: str
    duration_seconds: int
    stamina_cost: float
    fatigue_delta: float
    exp_gain: int
    injury_triggered: bool
    started_at: datetime
    ends_at: datetime
    claimed_at: datetime | None


class InjuryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fighter_id: int
    body_part: str
    severity: int
    status: str
    remaining_seconds: int


@router.get("/{fighter_id}", response_model=PhysiologyResponse)
def get_physiology_endpoint(fighter_id: int, db: Session = Depends(get_db)) -> PhysiologyResponse:
    try:
        phys = get_or_create_physiology(db, fighter_id)
        db.commit()
        db.refresh(phys)
        return phys
    except FighterNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{fighter_id}/tick", response_model=PhysiologyResponse)
def tick_physiology_endpoint(fighter_id: int, db: Session = Depends(get_db)) -> PhysiologyResponse:
    try:
        return apply_stamina_regen(db, fighter_id)
    except FighterNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{fighter_id}/trainings/start", response_model=TrainingSessionResponse, status_code=status.HTTP_201_CREATED)
def start_training_endpoint(
    fighter_id: int,
    payload: TrainingStartRequest,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> TrainingSessionResponse:
    try:
        return start_training_session(
            db,
            fighter_id,
            current_account.id,
            payload.training_type,
            idempotency_key=payload.idempotency_key,
        )
    except FighterNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ForbiddenFighterError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvalidTrainingTypeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except OverlappingSessionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except InsufficientStaminaError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/{fighter_id}/trainings/{session_id}/claim", response_model=TrainingSessionResponse)
def claim_training_endpoint(
    fighter_id: int,
    session_id: int,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> TrainingSessionResponse:
    try:
        session = claim_training_session(db, session_id, current_account.id)
        if session.fighter_id != fighter_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training session not found")
        return session
    except (FighterNotFoundError, SessionNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ForbiddenFighterError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except RewardAlreadyClaimedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except SessionNotCompletedError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{fighter_id}/injuries/{injury_id}/rehab", response_model=InjuryResponse)
def rehab_injury_endpoint(
    fighter_id: int,
    injury_id: int,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> InjuryResponse:
    try:
        inj = rehab_injury(db, injury_id, current_account.id)
        if inj.fighter_id != fighter_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Injury not found")
        return inj
    except (FighterNotFoundError, InjuryNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ForbiddenFighterError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
