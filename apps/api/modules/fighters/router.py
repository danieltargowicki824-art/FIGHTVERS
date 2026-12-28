from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.router import get_current_account
from apps.api.modules.fighters.schemas import (
    FighterCreateRequest,
    FighterResponse,
    FighterUpdateRequest,
)
from apps.api.modules.fighters.service import (
    AccountNotFoundError,
    DuplicateFighterNameError,
    FighterForbiddenError,
    FighterNotFoundError,
    InvalidGenderError,
    InvalidWeightClassError,
    create_fighter,
    get_fighter,
    get_leaderboard,
    list_account_fighters,
    update_fighter_profile,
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
        return create_fighter(
            db,
            payload.account_id,
            payload.ring_name,
            payload.weight_class,
            payload.stance,
            gender=payload.gender,
        )
    except AccountNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (InvalidGenderError, InvalidWeightClassError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DuplicateFighterNameError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

@router.patch("/{fighter_id}", response_model=FighterResponse)
def update_fighter_endpoint(
    fighter_id: int,
    payload: FighterUpdateRequest,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> FighterResponse:
    try:
        return update_fighter_profile(
            db,
            fighter_id,
            current_account.id,
            ring_name=payload.ring_name,
            weight_class=payload.weight_class,
            stance=payload.stance,
        )
    except FighterNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except FighterForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except (InvalidGenderError, InvalidWeightClassError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DuplicateFighterNameError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

@router.get("/leaderboard", response_model=list[FighterResponse])
def get_leaderboard_endpoint(
    weight_class: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[FighterResponse]:
    try:
        return get_leaderboard(db, weight_class=weight_class, limit=limit)
    except InvalidWeightClassError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

@router.get("/{fighter_id}", response_model=FighterResponse)
def get_fighter_endpoint(fighter_id: int, db: Session = Depends(get_db)) -> FighterResponse:
    fighter = get_fighter(db, fighter_id)
    if fighter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fighter not found")
    return fighter

@router.get("/account/{account_id}", response_model=list[FighterResponse])
def list_account_fighters_endpoint(account_id: int, db: Session = Depends(get_db)) -> list[FighterResponse]:
    return list_account_fighters(db, account_id)
