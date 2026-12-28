from pwdlib import PasswordHash
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from apps.api.modules.auth.models import MAX_ACCOUNTS_PER_PLAYER, Account, AuditLog, Player

password_hasher = PasswordHash.recommended()

class AccountLimitError(Exception):
    pass

class DuplicateAccountError(Exception):
    pass

def create_player(db: Session) -> Player:
    player = Player()
    db.add(player)
    db.commit()
    db.refresh(player)
    return player

def register_account(db: Session, player_id: int, username: str, email: str, password: str) -> Account:
    player = db.get(Player, player_id)
    if player is None:
        raise ValueError("Player not found")

    count = db.scalar(select(func.count(Account.id)).where(Account.player_id == player_id)) or 0
    if count >= MAX_ACCOUNTS_PER_PLAYER:
        db.add(AuditLog(player_id=player_id, action="ACCOUNT_LIMIT_REJECTED", detail=f"Limit {MAX_ACCOUNTS_PER_PLAYER} reached"))
        db.commit()
        raise AccountLimitError(f"Maximum of {MAX_ACCOUNTS_PER_PLAYER} accounts per player reached")

    normalized_email = email.strip().lower()
    normalized_username = username.strip()
    exists = db.scalar(
        select(Account.id).where((Account.email == normalized_email) | (Account.username == normalized_username))
    )
    if exists is not None:
        raise DuplicateAccountError("Username or email already exists")

    account = Account(
        player_id=player_id,
        username=normalized_username,
        email=normalized_email,
        password_hash=password_hasher.hash(password),
    )
    db.add(account)
    db.add(AuditLog(player_id=player_id, action="ACCOUNT_REGISTERED", detail=f"username={normalized_username}"))
    db.commit()
    db.refresh(account)
    return account