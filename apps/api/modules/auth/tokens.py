import base64
import hashlib
import hmac
import json
import os
import time

_DEV_SECRET = "dev-only-change-in-prod-secret"
DEFAULT_TTL_SECONDS = 3600

def _get_secret_key() -> str:
    env = os.getenv("FIGHTVERSE_ENV", "development").strip().lower()
    secret = os.getenv("FIGHTVERSE_AUTH_SECRET")
    if secret and secret.strip():
        return secret.strip()
    if env in {"prod", "production"}:
        raise RuntimeError("FIGHTVERSE_AUTH_SECRET must be set in production")
    return _DEV_SECRET

def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))

def create_access_token(account_id: int, player_id: int, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> str:
    secret_key = _get_secret_key()
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    payload = _b64url_encode(
        json.dumps(
            {"sub": str(account_id), "pid": player_id, "exp": int(time.time()) + ttl_seconds},
            separators=(",", ":"),
        ).encode("utf-8")
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url_encode(sig)}"

def verify_access_token(token: str) -> dict[str, int]:
    secret_key = _get_secret_key()
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid token format")
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid token signature")
    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    exp = int(payload.get("exp", 0))
    if exp < int(time.time()):
        raise ValueError("Token expired")
    return {"account_id": int(payload["sub"]), "player_id": int(payload["pid"])}