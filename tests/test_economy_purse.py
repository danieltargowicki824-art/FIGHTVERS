import uuid

from apps.api.db import Base, SessionLocal, engine
from apps.api.modules.economy.service import get_or_create_wallet, settle_fight_purse


def test_settle_fight_purse_is_idempotent() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        nonce = uuid.uuid4().int % 900000
        winner_account_id = 950000 + nonce
        loser_account_id = 960000 + nonce
        fight_id = 700000000 + nonce

        w_wallet = get_or_create_wallet(db, winner_account_id)
        l_wallet = get_or_create_wallet(db, loser_account_id)
        assert w_wallet.balance == 0
        assert l_wallet.balance == 0

        txs_first = settle_fight_purse(
            db,
            fight_id=fight_id,
            winner_account_id=winner_account_id,
            loser_account_id=loser_account_id,
            total_purse=1000,
            loser_share_ratio=0.25,
        )
        assert len(txs_first) == 2

        txs_second = settle_fight_purse(
            db,
            fight_id=fight_id,
            winner_account_id=winner_account_id,
            loser_account_id=loser_account_id,
            total_purse=1000,
            loser_share_ratio=0.25,
        )
        assert [t.id for t in txs_first] == [t.id for t in txs_second]

        db.refresh(w_wallet)
        db.refresh(l_wallet)
        assert w_wallet.balance == 750
        assert l_wallet.balance == 250
    finally:
        db.close()