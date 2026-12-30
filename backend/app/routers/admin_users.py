from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import AuthorizationContext, require_permission
from app.schemas import RoleAssignmentRequest, RoleAssignmentResponse
from app.services.admin_service import AdminProvisioningError, assign_role, revoke_role

router = APIRouter(prefix="/api/v1/admin/users", tags=["Admin Users"])
require_user_management = require_permission("users:manage", csrf=True, allow_legacy_admin_token=False)


def _response(user, roles: list[str]) -> RoleAssignmentResponse:
    return RoleAssignmentResponse(user_id=user.id, email=user.email, roles=roles)


@router.post("/{user_id}/roles", response_model=RoleAssignmentResponse)
def add_role(
    user_id: UUID,
    payload: RoleAssignmentRequest,
    authz: AuthorizationContext = Depends(require_user_management),
    db: Session = Depends(get_db),
) -> RoleAssignmentResponse:
    if authz.auth is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    try:
        user, roles = assign_role(db, actor_user=authz.auth.user, target_user_id=user_id, role_name=payload.role)
        return _response(user, roles)
    except AdminProvisioningError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable.") from exc


@router.delete("/{user_id}/roles/{role_name}", response_model=RoleAssignmentResponse)
def remove_role(
    user_id: UUID,
    role_name: str,
    authz: AuthorizationContext = Depends(require_user_management),
    db: Session = Depends(get_db),
) -> RoleAssignmentResponse:
    if authz.auth is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    try:
        user, roles = revoke_role(db, actor_user=authz.auth.user, target_user_id=user_id, role_name=role_name)
        return _response(user, roles)
    except AdminProvisioningError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable.") from exc
