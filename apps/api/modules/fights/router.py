from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.router import get_current_account
from apps.api.modules.fights.schemas import FightResponse, FightSimulateRequest
from apps.api.modules.fights.service import FighterNotFoundError, InvalidMatchupError, simulate_fight

router = APIRouter(prefix="/fights", tags=["fights"])

@router.post("/simulate", response_model=FightResponse, status_code=status.HTTP_201_CREATED)
def simulate_fight_endpoint(
    payload: FightSimulateRequest,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> FightResponse:
    try:
        return simulate_fight(db, payload.fighter_a_id, payload.fighter_b_id, payload.seed, payload.rounds)
    except FighterNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidMatchupError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc