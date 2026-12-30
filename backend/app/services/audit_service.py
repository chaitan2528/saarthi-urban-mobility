from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import AdminAuditLog


def record_admin_action(
    db: Session,
    *,
    actor_user_id: UUID | None,
    actor_label: str,
    action: str,
    target_type: str,
    target_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AdminAuditLog(
            actor_user_id=actor_user_id,
            actor_label=actor_label,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details,
        )
    )
