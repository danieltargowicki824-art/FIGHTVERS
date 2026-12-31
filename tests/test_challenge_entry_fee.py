from pathlib import Path
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from apps.api.db import Base
from apps.api.modules.auth.models import Account
from apps.api.modules.challenges.models import Challenge
from apps.api.modules.challenges.service import (
    accept_and_simulate_challenge,
    create_challenge,
    decline_challenge,
)
from apps.api.modules.economy.models import Wallet, WalletTransaction
from apps.api.modules.economy.service import apply_transaction, get_or_create_wallet
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.models import Fight


def _make_session(tmp_path: Path):
    db_path = tmp_path / "entry_fee.sqlite"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SessionLocal()


def _seed_fighters(db):
    acc_a = Account(player_id="player-a", username="alpha", email="a@example.com", password_hash="x")
    acc_b = Account(player_id="player-b", username="beta", email="b@example.com", password_hash="x")
    db.add_all([acc_a, acc_b])
    db.commit()
    db.refresh(acc_a)
    db.refresh(acc_b)

    f_a = Fighter(account_id=acc_a.id, ring_name="Alpha", gender="M", weight_class="LW", stance="ORTHODOX")
    f_b = Fighter(account_id=acc_b.id, ring_name="Beta", gender="M", weight_class="LW", stance="SOUTHPAW")
    db.add_all([f_a, f_b])
    db.commit()
    db.refresh(f_a)
    db.refresh(f_b)

    get_or_create_wallet(db, acc_a.id)
    get_or_create_wallet(db, acc_b.id)
    apply_transaction(db, account_id=acc_a.id, tx_type="CREDIT", amount=500, reference="seed", idempotency_key="seed-a")
    apply_transaction(db, account_id=acc_b.id, tx_type="CREDIT", amount=500, reference="seed", idempotency_key="seed-b")
    return acc_a, acc_b, f_a, f_b


def test_entry_fee_decline_refunds_challenger_idempotently(tmp_path: Path):
    db = _make_session(tmp_path)
    try:
        acc_a, acc_b, f_a, f_b = _seed_fighters(db)

        ch = create_challenge(
            db,
            actor_account_id=acc_a.id,
            challenger_fighter_id=f_a.id,
            challenged_fighter_id=f_b.id,
            entry_fee=200,
        )
        assert db.query(Wallet).filter_by(account_id=acc_a.id).one().balance == 300

        declined = decline_challenge(db, actor_account_id=acc_b.id, challenge_id=ch.id)
        assert declined.status == "DECLINED"
        assert db.query(Wallet).filter_by(account_id=acc_a.id).one().balance == 500

        refund_txs = (
            db.query(WalletTransaction)
            .filter_by(idempotency_key=f"challenge-entry-refund:{ch.id}:{acc_a.id}")
            .all()
        )
        assert len(refund_txs) == 1
        assert refund_txs[0].tx_type == "CREDIT"
        assert refund_txs[0].amount == 200
    finally:
        db.close()


def test_entry_fee_insufficient_balance_rolls_back_challenge(tmp_path: Path):
    db = _make_session(tmp_path)
    try:
        acc_a, acc_b, f_a, f_b = _seed_fighters(db)

        try:
            create_challenge(
                db,
                actor_account_id=acc_a.id,
                challenger_fighter_id=f_a.id,
                challenged_fighter_id=f_b.id,
                entry_fee=900,
            )
            assert False, "Expected 409 HTTPException"
        except HTTPException as exc:
            assert exc.status_code == 409

        assert db.query(Challenge).count() == 0
        assert db.query(Wallet).filter_by(account_id=acc_a.id).one().balance == 500
    finally:
        db.close()

def test_ensure_sqlite_schema_adds_entry_fee_to_legacy_table(tmp_path: Path):
    from sqlalchemy import text
    from apps.api.db import ensure_sqlite_schema

    db_path = tmp_path / "legacy.sqlite"
    legacy_engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    with legacy_engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE challenges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    challenger_fighter_id INTEGER NOT NULL,
                    challenged_fighter_id INTEGER NOT NULL,
                    seed INTEGER NOT NULL DEFAULT 42,
                    rounds INTEGER NOT NULL DEFAULT 3,
                    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
                    fight_id INTEGER NULL
                )
                """
            )
        )
        conn.execute(
            text(
                "INSERT INTO challenges (challenger_fighter_id, challenged_fighter_id) VALUES (1, 2)"
            )
        )

    ensure_sqlite_schema(legacy_engine)
    ensure_sqlite_schema(legacy_engine)

    with legacy_engine.connect() as conn:
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(challenges)"))]
        row = conn.execute(text("SELECT entry_fee FROM challenges WHERE id = 1")).one()

    assert "entry_fee" in cols
    assert row[0] == 0


def test_charge_challenge_entry_fee_is_idempotent(tmp_path: Path):
    from apps.api.modules.economy.service import charge_challenge_entry_fee

    db = _make_session(tmp_path)
    try:
        acc_a, _, _, _ = _seed_fighters(db)

        tx1 = charge_challenge_entry_fee(
            db,
            challenge_id=99,
            account_id=acc_a.id,
            amount=150,
            role="challenged",
        )
        tx2 = charge_challenge_entry_fee(
            db,
            challenge_id=99,
            account_id=acc_a.id,
            amount=150,
            role="challenged",
        )

        assert tx1 is not None and tx2 is not None
        assert tx1.id == tx2.id
        assert db.query(Wallet).filter_by(account_id=acc_a.id).one().balance == 350
        assert (
            db.query(WalletTransaction)
            .filter_by(idempotency_key=f"challenge-entry:99:challenged:{acc_a.id}")
            .count()
            == 1
        )
    finally:
        db.close()

def test_settle_challenge_entry_fee_payout_is_idempotent(tmp_path: Path):
    from apps.api.modules.economy.service import settle_challenge_entry_fee

    db = _make_session(tmp_path)
    try:
        acc_a, acc_b, _, _ = _seed_fighters(db)

        tx1 = settle_challenge_entry_fee(
            db,
            challenge_id=101,
            entry_fee=100,
            challenger_account_id=acc_a.id,
            challenged_account_id=acc_b.id,
            winner_account_id=acc_a.id,
        )
        tx2 = settle_challenge_entry_fee(
            db,
            challenge_id=101,
            entry_fee=100,
            challenger_account_id=acc_a.id,
            challenged_account_id=acc_b.id,
            winner_account_id=acc_a.id,
        )

        assert len(tx1) == 1 and len(tx2) == 1
        assert tx1[0].id == tx2[0].id
        assert db.query(Wallet).filter_by(account_id=acc_a.id).one().balance == 700
        assert (
            db.query(WalletTransaction)
            .filter_by(idempotency_key=f"challenge-entry-payout:101:{acc_a.id}")
            .count()
            == 1
        )
    finally:
        db.close()


def test_settle_challenge_entry_fee_draw_refunds_both(tmp_path: Path):
    from apps.api.modules.economy.service import settle_challenge_entry_fee

    db = _make_session(tmp_path)
    try:
        acc_a, acc_b, _, _ = _seed_fighters(db)

        txs = settle_challenge_entry_fee(
            db,
            challenge_id=102,
            entry_fee=100,
            challenger_account_id=acc_a.id,
            challenged_account_id=acc_b.id,
            winner_account_id=None,
        )

        assert len(txs) == 2
        assert db.query(Wallet).filter_by(account_id=acc_a.id).one().balance == 600
        assert db.query(Wallet).filter_by(account_id=acc_b.id).one().balance == 600
    finally:
        db.close()

def test_accept_and_simulate_challenge_settles_entry_fee_e2e(tmp_path: Path):
    from apps.api.modules.challenges.service import (
        accept_and_simulate_challenge,
        create_challenge,
    )
    from apps.api.modules.economy.service import settle_challenge_entry_fee

    db = _make_session(tmp_path)
    try:
        acc_a, acc_b, fighter_a, fighter_b = _seed_fighters(db)
        fee = 100

        ch = create_challenge(
            db,
            actor_account_id=acc_a.id,
            challenger_fighter_id=fighter_a.id,
            challenged_fighter_id=fighter_b.id,
            seed=42,
            rounds=3,
            entry_fee=fee,
        )

        wallet_a = db.query(Wallet).filter_by(account_id=acc_a.id).one()
        wallet_b = db.query(Wallet).filter_by(account_id=acc_b.id).one()
        assert wallet_a.balance == 500 - fee
        assert wallet_b.balance == 500

        completed = accept_and_simulate_challenge(
            db,
            actor_account_id=acc_b.id,
            challenge_id=ch.id,
            engine_version="v1",
        )

        assert completed.status == "COMPLETED"
        assert completed.fight_id is not None

        db.refresh(wallet_a)
        db.refresh(wallet_b)

        # Suma sald obu portfeli musi być zachowana (zero inflacji/wycieku)
        fight_purse_total = sum(tx.amount for tx in db.query(WalletTransaction).filter(WalletTransaction.tx_type == "PURSE", WalletTransaction.reference.like(f"fight:{completed.fight_id}:%")).all())
        assert wallet_a.balance + wallet_b.balance == 1000 + fight_purse_total

        # Ponowne wywołanie rozliczenia dla tego samego wyzwania nie może zmienić sald
        winner_account_id = (
            acc_a.id if wallet_a.balance > wallet_b.balance else (
                acc_b.id if wallet_b.balance > wallet_a.balance else None
            )
        )
        before_a, before_b = wallet_a.balance, wallet_b.balance
        settle_challenge_entry_fee(
            db,
            challenge_id=ch.id,
            entry_fee=fee,
            challenger_account_id=acc_a.id,
            challenged_account_id=acc_b.id,
            winner_account_id=winner_account_id,
        )
        db.refresh(wallet_a)
        db.refresh(wallet_b)
        assert wallet_a.balance == before_a
        assert wallet_b.balance == before_b
    finally:
        db.close()
