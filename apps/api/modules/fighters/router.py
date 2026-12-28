from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.router import get_current_account
from apps.api.modules.fighters.schemas import FighterCreateRequest, FighterResponse
from apps.api.modules.fighters.service import (
    AccountNotFoundError,
    DuplicateFighterNameError,
    InvalidWeightClassError,
    create_fighter,
    get_fighter,
    list_account_fighters,
)

router = APIRouter(prefix="/fighters", tags=["fighters"])

@router.post("", response_model=FighterResponse, status_code=status.HTTP_201_CREATED)
def create_fighter_endpoint(
    payload: FighterCreateRequest,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> FighterResponse:
    if payload.account_id != current_account.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot create fighter for another account")
    try:
        return create_fighter(db, payload.account_id, payload.ring_name, payload.weight_class, payload.stance)
    except AccountNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (DuplicateFighterNameError, InvalidWeightClassError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

@router.get("/{fighter_id}", response_model=FighterResponse)
def get_fighter_endpoint(fighter_id: int, db: Session = Depends(get_db)) -> FighterResponse:
    fighter = get_fighter(db, fighter_id)
    if fighter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fighter not found")
    return fighter

@router.get("/account/{account_id}", response_model=list[FighterResponse])
def list_account_fighters_endpoint(account_id: int, db: Session = Depends(get_db)) -> list[FighterResponse]:
    return list_account_fighters(db, account_id)