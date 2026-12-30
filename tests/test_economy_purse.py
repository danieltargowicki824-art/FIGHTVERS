from apps.api.db import SessionLocal, Base, engine
from apps.api.modules.economy.service import get_or_create_wallet, settle_fight_purse


def test_settle_fight_purse_is_idempotent() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        w_wallet = get_or_create_wallet(db, 9501)
        l_wallet = get_or_create_wallet(db, 9502)
        w_start = w_wallet.balance
        l_start = l_wallet.balance

        txs_first = settle_fight_purse(
            db,
            fight_id=777001,
            winner_account_id=9501,
            loser_account_id=9502,
            total_purse=1000,
            loser_share_ratio=0.25,
        )
        assert len(txs_first) == 2

        txs_second = settle_fight_purse(
            db,
            fight_id=777001,
            winner_account_id=9501,
            loser_account_id=9502,
            total_purse=1000,
            loser_share_ratio=0.25,
        )
        assert [t.id for t in txs_first] == [t.id for t in txs_second]

        db.refresh(w_wallet)
        db.refresh(l_wallet)
        assert w_wallet.balance == w_start + 750
        assert l_wallet.balance == l_start + 250
    finally:
        db.close()