from fastapi import Request
from sqlalchemy.orm import Session

from .models import AuditLog


def record(db: Session, request: Request | None, actor_id, action: str, target: str | None = None, details: dict | None = None):
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            target=target,
            details=details,
            ip=request.client.host if request and request.client else None,
        )
    )
