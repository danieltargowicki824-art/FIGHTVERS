from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.schemas import (
    AccountRegisterRequest,
    AccountResponse,
    LoginRequest,
    LoginResponse,
    PlayerResponse,
)
from apps.api.modules.auth.service import (
    AccountLimitError,
    DuplicateAccountError,
    InvalidCredentialsError,
    PlayerNotFoundError,
    authenticate_account,
    create_player,
    register_account,
)

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/players", response_model=PlayerResponse, status_code=status.HTTP_201_CREATED)
def create_player_endpoint(db: Session = Depends(get_db)) -> PlayerResponse:
    return create_player(db)

@router.post("/accounts/register", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def register_account_endpoint(payload: AccountRegisterRequest, db: Session = Depends(get_db)) -> AccountResponse:
    try:
        return register_account(db, payload.player_id, payload.username, payload.email, payload.password)
    except PlayerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (AccountLimitError, DuplicateAccountError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

@router.post("/login", response_model=LoginResponse)
def login_endpoint(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    try:
        account = authenticate_account(db, payload.identifier, payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    return LoginResponse(
        account_id=account.id,
        player_id=account.player_id,
        username=account.username,
        status=account.status,
    )