from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.router import get_current_account
from apps.api.modules.seasons.schemas import SeasonCreateRequest, SeasonResponse
from apps.api.modules.seasons.service import (
    DuplicateSeasonError,
    InvalidWeightClassError,
    create_season,
    list_seasons,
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