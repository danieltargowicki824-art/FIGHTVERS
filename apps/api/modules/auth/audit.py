from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from apps.api.modules.auth.models import AuditLog


def record_audit_log(
    db: Session,
    *,
    player_id: int | None,
    action: str,
    detail: dict[str, Any] | str | None = None,
) -> AuditLog:
    if isinstance(detail, dict):
        serialized = json.dumps(detail, separators=(",", ":"), sort_keys=True)
    else:
        serialized = detail

    entry = AuditLog(
        player_id=player_id,
        action=action,
        detail=serialized,
    )
    db.add(entry)
    return entry
