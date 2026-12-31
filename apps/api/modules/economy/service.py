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

def settle_fight_purse(
    db: Session,
    *,
    fight_id: int,
    winner_account_id: int,
    loser_account_id: int | None = None,
    total_purse: int = 1000,
    loser_share_ratio: float = 0.25,
) -> list[WalletTransaction]:
    if total_purse <= 0:
        return []

    loser_amount = int(total_purse * loser_share_ratio) if loser_account_id else 0
    winner_amount = max(0, total_purse - loser_amount)
    txs: list[WalletTransaction] = []

    if winner_amount > 0:
        txs.append(
            apply_transaction(
                db,
                account_id=winner_account_id,
                tx_type="PURSE",
                amount=winner_amount,
                reference=f"fight:{fight_id}:winner",
                idempotency_key=f"fight-purse:{fight_id}:w:{winner_account_id}",
            )
        )

    if loser_account_id and loser_amount > 0:
        txs.append(
            apply_transaction(
                db,
                account_id=loser_account_id,
                tx_type="PURSE",
                amount=loser_amount,
                reference=f"fight:{fight_id}:loser",
                idempotency_key=f"fight-purse:{fight_id}:l:{loser_account_id}",
            )
        )

    return txs

def charge_challenge_entry_fee(
    db: Session,
    *,
    challenge_id: int,
    account_id: int,
    amount: int,
    role: str,
) -> WalletTransaction | None:
    if amount <= 0:
        return None
    return apply_transaction(
        db,
        account_id=account_id,
        tx_type="ENTRY_FEE",
        amount=amount,
        reference=f"challenge:{challenge_id}:entry_fee:{role}",
        idempotency_key=f"challenge-entry:{challenge_id}:{role}:{account_id}",
    )


def refund_challenge_entry_fee(
    db: Session,
    *,
    challenge_id: int,
    account_id: int,
    amount: int,
) -> WalletTransaction | None:
    if amount <= 0:
        return None
    return apply_transaction(
        db,
        account_id=account_id,
        tx_type="CREDIT",
        amount=amount,
        reference=f"challenge:{challenge_id}:entry_fee:refund",
        idempotency_key=f"challenge-entry-refund:{challenge_id}:{account_id}",
    )

def settle_challenge_entry_fee(
    db: Session,
    *,
    challenge_id: int,
    entry_fee: int,
    challenger_account_id: int,
    challenged_account_id: int,
    winner_account_id: int | None,
) -> list[WalletTransaction]:
    if entry_fee <= 0:
        return []

    if winner_account_id is not None:
        pool = entry_fee * 2
        tx = apply_transaction(
            db,
            account_id=winner_account_id,
            tx_type="PURSE",
            amount=pool,
            reference=f"challenge:{challenge_id}:entry_fee:payout",
            idempotency_key=f"challenge-entry-payout:{challenge_id}:{winner_account_id}",
        )
        return [tx]

    txs: list[WalletTransaction] = []
    for account_id in (challenger_account_id, challenged_account_id):
        refund_tx = refund_challenge_entry_fee(
            db,
            challenge_id=challenge_id,
            account_id=account_id,
            amount=entry_fee,
        )
        if refund_tx is not None:
            txs.append(refund_tx)
    return txs
