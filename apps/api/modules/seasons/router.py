from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.router import get_current_account
from apps.api.modules.seasons.schemas import (
    SeasonCreateRequest,
    SeasonEntryCreateRequest,
    SeasonEntryResponse,
    SeasonResponse,
)
from apps.api.modules.seasons.service import (
    DuplicateEntryError,
    DuplicateSeasonError,
    EntryOwnershipError,
    FighterNotFoundError,
    InvalidEntryError,
    InvalidWeightClassError,
    SeasonNotFoundError,
    create_season,
    enroll_fighter,
    list_seasons,
    list_standings,
)

router = APIRouter(prefix="/seasons", tags=["seasons"])

@router.post("", response_model=SeasonResponse, status_code=status.HTTP_201_CREATED)
def create_season_endpoint(
    payload: SeasonCreateRequest,
    _current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> SeasonResponse:
    try:
        return create_season(db, name=payload.name, weight_class=payload.weight_class)
    except InvalidWeightClassError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DuplicateSeasonError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

@router.get("", response_model=list[SeasonResponse])
def list_seasons_endpoint(
    weight_class: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[SeasonResponse]:
    return list_seasons(db, weight_class=weight_class)

@router.post("/{season_id}/entries", response_model=SeasonEntryResponse, status_code=status.HTTP_201_CREATED)
def enroll_fighter_endpoint(
    season_id: int,
    payload: SeasonEntryCreateRequest,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> SeasonEntryResponse:
    try:
        return enroll_fighter(
            db,
            actor_account_id=current_account.id,
            season_id=season_id,
            fighter_id=payload.fighter_id,
        )
    except (SeasonNotFoundError, FighterNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except EntryOwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvalidEntryError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DuplicateEntryError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

@router.get("/{season_id}/standings", response_model=list[SeasonEntryResponse])
def list_standings_endpoint(
    season_id: int,
    db: Session = Depends(get_db),
) -> list[SeasonEntryResponse]:
    try:
        return list_standings(db, season_id=season_id)
    except SeasonNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc