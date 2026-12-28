from pwdlib import PasswordHash
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from apps.api.modules.auth.models import MAX_ACCOUNTS_PER_PLAYER, Account, AuditLog, Player

password_hasher = PasswordHash.recommended()

class AccountLimitError(Exception):
    pass

class DuplicateAccountError(Exception):
    pass

class PlayerNotFoundError(Exception):
    pass

class InvalidCredentialsError(Exception):
    pass

def create_player(db: Session) -> Player:
    player = Player()
    db.add(player)
    db.commit()
    db.refresh(player)
    return player

def register_account(db: Session, player_id: int, username: str, email: str, password: str) -> Account:
    dialect = db.get_bind().dialect.name if db.get_bind() is not None else ""

    stmt = select(Player).where(Player.id == player_id)
    if dialect == "postgresql":
        stmt = stmt.with_for_update()
    player = db.execute(stmt).scalar_one_or_none()
    if player is None:
        raise PlayerNotFoundError("Player not found")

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
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateAccountError("Username or email already exists") from exc
    db.refresh(account)
    return account

def authenticate_account(db: Session, identifier: str, password: str) -> Account:
    normalized = identifier.strip().lower()
    account = db.scalar(
        select(Account).where((Account.email == normalized) | (Account.username == identifier.strip()))
    )
    if account is None or account.status != "ACTIVE" or not password_hasher.verify(password, account.password_hash):
        player_id = account.player_id if account is not None else None
        db.add(AuditLog(player_id=player_id, action="LOGIN_FAILED", detail="invalid_credentials"))
        db.commit()
        raise InvalidCredentialsError("Invalid credentials")

    db.add(AuditLog(player_id=account.player_id, action="LOGIN_SUCCEEDED", detail=f"account_id={account.id}"))
    db.commit()
    return account
