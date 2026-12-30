from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from apps.api.db import get_db
from .models import WalletTransaction
from .schemas import WalletAdjustRequest, WalletResponse, WalletTransactionResponse
from .service import apply_transaction, get_or_create_wallet

router = APIRouter(prefix="/economy", tags=["economy"])


@router.get("/wallets/{account_id}", response_model=WalletResponse)
def get_wallet(account_id: int, db: Session = Depends(get_db)) -> WalletResponse:
    wallet = get_or_create_wallet(db, account_id)
    return WalletResponse.model_validate(wallet, from_attributes=True)


@router.post("/transactions", response_model=WalletTransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: WalletAdjustRequest,
    db: Session = Depends(get_db),
) -> WalletTransactionResponse:
    tx = apply_transaction(
        db,
        account_id=payload.account_id,
        tx_type=payload.tx_type,
        amount=payload.amount,
        reference=payload.reference,
        idempotency_key=payload.idempotency_key,
    )
    return WalletTransactionResponse.model_validate(tx, from_attributes=True)


@router.get("/wallets/{account_id}/transactions", response_model=list[WalletTransactionResponse])
def list_transactions(
    account_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[WalletTransactionResponse]:
    wallet = get_or_create_wallet(db, account_id)
    txs = (
        db.query(WalletTransaction)
        .filter_by(wallet_id=wallet.id)
        .order_by(WalletTransaction.id.desc())
        .limit(limit)
        .all()
    )
    return [WalletTransactionResponse.model_validate(t, from_attributes=True) for t in txs]