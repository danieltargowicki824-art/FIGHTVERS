import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from apps.api.db import Base
from apps.api.modules.auth.models import Account
from apps.api.modules.auth.service import (
    AccountLimitError,
    DuplicateAccountError,
    create_player,
    password_hasher,
    register_account,
)

def test_account_limit_and_hashing():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        player = create_player(db)
        for i in range(3):
            acc = register_account(db, player.id, f"fighter_{i}", f"f{i}@example.com", "SecretPass123!")
            assert acc.password_hash != "SecretPass123!"
            assert password_hasher.verify("SecretPass123!", acc.password_hash)

        with pytest.raises(AccountLimitError):
            register_account(db, player.id, "fighter_3", "f3@example.com", "SecretPass123!")

        other_player = create_player(db)
        with pytest.raises(DuplicateAccountError):
            register_account(db, other_player.id, "fighter_1", "other@example.com", "SecretPass123!")

        assert db.query(Account).count() == 3