from fastapi import Body, APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from apps.api.db import get_db
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.router import get_current_account
from apps.api.modules.challenges.schemas import ChallengeAcceptRequest, ChallengeCreateRequest, ChallengeResponse
from apps.api.modules.challenges.service import (
    ChallengeNotFoundError,
    ChallengeOwnershipError,
    ChallengeStateError,
    InvalidChallengeError,
    accept_and_simulate_challenge,
    create_challenge,
    decline_challenge,
    list_challenges,
)

router = APIRouter(prefix="/challenges", tags=["challenges"])

@router.post("", response_model=ChallengeResponse, status_code=status.HTTP_201_CREATED)
def create_challenge_endpoint(
    payload: ChallengeCreateRequest,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> ChallengeResponse:
    try:
        return create_challenge(
            db,
            actor_account_id=current_account.id,
            challenger_fighter_id=payload.challenger_fighter_id,
            challenged_fighter_id=payload.challenged_fighter_id,
            entry_fee=payload.entry_fee,
            seed=payload.seed,
            rounds=payload.rounds,
        )
    except ChallengeNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ChallengeOwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvalidChallengeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

@router.get("", response_model=list[ChallengeResponse])
def list_challenges_endpoint(
    fighter_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ChallengeResponse]:
    return list_challenges(db, fighter_id=fighter_id)

@router.post("/{challenge_id}/accept", response_model=ChallengeResponse)
def accept_challenge_endpoint(
    challenge_id: int,
    payload: ChallengeAcceptRequest | None = Body(default=None),
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> ChallengeResponse:
    engine_version = payload.engine_version if payload and payload.engine_version else "v1"
    try:
        return accept_and_simulate_challenge(
            db,
            actor_account_id=current_account.id,
            challenge_id=challenge_id,
            engine_version=engine_version,
        )
    except ChallengeNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ChallengeOwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ChallengeStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

@router.post("/{challenge_id}/decline", response_model=ChallengeResponse)
def decline_challenge_endpoint(
    challenge_id: int,
    current_account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> ChallengeResponse:
    try:
        return decline_challenge(db, actor_account_id=current_account.id, challenge_id=challenge_id)
    except ChallengeNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ChallengeOwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ChallengeStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
