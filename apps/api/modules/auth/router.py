from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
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
from apps.api.modules.auth.tokens import create_access_token, verify_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

def get_current_account(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Account:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        claims = verify_access_token(token)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc
    account = db.get(Account, claims["account_id"])
    if account is None or account.status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive or missing")
    return account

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
    token = create_access_token(account.id, account.player_id)
    return LoginResponse(
        access_token=token,
        account_id=account.id,
        player_id=account.player_id,
        username=account.username,
        status=account.status,
    )