from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from .models import Wallet, WalletTransaction


def get_or_create_wallet(db: Session, account_id: int) -> Wallet:
    wallet = db.query(Wallet).filter_by(account_id=account_id).first()
    if wallet is not None:
        return wallet
    wallet = Wallet(account_id=account_id, balance=0, currency="FV")
    db.add(wallet)
    db.commit()
    db.refresh(wallet)
    return wallet


def apply_transaction(
    db: Session,
    *,
    account_id: int,
    tx_type: str,
    amount: int,
    reference: str | None = None,
    idempotency_key: str | None = None,
) -> WalletTransaction:
    if idempotency_key:
        existing = db.query(WalletTransaction).filter_by(idempotency_key=idempotency_key).first()
        if existing is not None:
            return existing

    wallet = get_or_create_wallet(db, account_id)
    delta = amount if tx_type in ("CREDIT", "PURSE") else -amount
    new_balance = wallet.balance + delta
    if new_balance < 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Insufficient wallet balance",
        )

    wallet.balance = new_balance
    wallet.updated_at = datetime.now(timezone.utc)

    tx = WalletTransaction(
        wallet_id=wallet.id,
        tx_type=tx_type,
        amount=amount,
        balance_after=new_balance,
        reference=reference,
        idempotency_key=idempotency_key,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx