import os
import pytest
from apps.api.modules.auth.tokens import create_access_token

def test_production_requires_auth_secret(monkeypatch):
    monkeypatch.setenv("FIGHTVERSE_ENV", "production")
    monkeypatch.delenv("FIGHTVERSE_AUTH_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="FIGHTVERSE_AUTH_SECRET"):
        create_access_token(account_id=1, player_id=1)