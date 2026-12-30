import uuid

from apps.api.db import Base, SessionLocal, engine
from apps.api.modules.economy.service import get_or_create_wallet, settle_fight_purse


def test_fight_purse_integration_idempotent_and_safe_fallback() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        nonce = uuid.uuid4().int % 900000
        winner_acc = 970000 + nonce
        loser_acc = 980000 + nonce
        fight_id = 800000000 + nonce

        w_wallet = get_or_create_wallet(db, winner_acc)
        l_wallet = get_or_create_wallet(db, loser_acc)
        assert w_wallet.balance == 0
        assert l_wallet.balance == 0

        first = settle_fight_purse(
            db,
            fight_id=fight_id,
            winner_account_id=winner_acc,
            loser_account_id=loser_acc,
            total_purse=1000,
            loser_share_ratio=0.25,
        )
        second = settle_fight_purse(
            db,
            fight_id=fight_id,
            winner_account_id=winner_acc,
            loser_account_id=loser_acc,
            total_purse=1000,
            loser_share_ratio=0.25,
        )

        assert [t.id for t in first] == [t.id for t in second]
        db.refresh(w_wallet)
        db.refresh(l_wallet)
        assert w_wallet.balance == 750
        assert l_wallet.balance == 250

        # Fallback when loser account is unknown/None
        solo_fight_id = fight_id + 1
        solo_txs = settle_fight_purse(
            db,
            fight_id=solo_fight_id,
            winner_account_id=winner_acc,
            loser_account_id=None,
            total_purse=400,
            loser_share_ratio=0.25,
        )
        assert len(solo_txs) >= 1
        db.refresh(w_wallet)
        assert w_wallet.balance == 1150
    finally:
        db.close()