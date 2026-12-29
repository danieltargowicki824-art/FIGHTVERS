from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.router import get_current_account
from apps.api.modules.fights.schemas import FightResponse, FightSimulateRequest
from apps.api.modules.fights.service import (
    FighterNotFoundError,
    FighterOwnershipError,
    InvalidMatchupError,
    get_fight,
    list_fighter_fights,
    simulate_fight,
)

router = APIRouter(prefix="/fights", tags=["fights"])

@router.post("/simulate", response_model=FightResponse, status_code=status.HTTP_201_CREATED)
def simulate_fight_endpoint(
    payload: FightSimulateRequest,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> FightResponse:
    try:
        return simulate_fight(
            db,
            payload.fighter_a_id,
            payload.fighter_b_id,
            payload.seed,
            payload.rounds,
            actor_account_id=current_account.id,
            engine_version=payload.engine_version,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except FighterNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except FighterOwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvalidMatchupError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

@router.get("/{fight_id}", response_model=FightResponse)
def get_fight_endpoint(fight_id: int, db: Session = Depends(get_db)) -> FightResponse:
    fight = get_fight(db, fight_id)
    if fight is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fight not found")
    return fight

@router.get("/fighter/{fighter_id}", response_model=list[FightResponse])
def list_fighter_fights_endpoint(fighter_id: int, db: Session = Depends(get_db)) -> list[FightResponse]:
    return list_fighter_fights(db, fighter_id)
