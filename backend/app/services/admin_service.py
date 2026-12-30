from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database import get_settings
from app.models import Role, User, UserRole
from app.services.audit_service import record_admin_action


class AdminProvisioningError(ValueError):
    pass


def _role_names(db: Session, user_id: UUID) -> set[str]:
    rows = db.scalars(
        select(Role.name).join(UserRole, UserRole.role_id == Role.id).where(UserRole.user_id == user_id)
    )
    return set(rows.all())


def _allowlisted_email(email: str) -> bool:
    configured = {
        value.strip().lower()
        for value in get_settings().admin_emails.split(",")
        if value.strip()
    }
    return email.strip().lower() in configured


def assign_role(db: Session, *, actor_user: User, target_user_id: UUID, role_name: str) -> tuple[User, list[str]]:
    actor_roles = _role_names(db, actor_user.id)
    target = db.get(User, target_user_id)
    role = db.scalar(select(Role).where(Role.name == role_name))
    if target is None or role is None:
        raise AdminProvisioningError("User or role not found.")
    if role_name in {"admin", "super_admin"} and "super_admin" not in actor_roles:
        raise AdminProvisioningError("Only a super administrator may assign privileged roles.")
    if role_name == "super_admin" and not _allowlisted_email(target.email):
        raise AdminProvisioningError("Super administrator email is not allowlisted.")
    if db.scalar(select(UserRole).where(UserRole.user_id == target.id, UserRole.role_id == role.id)) is None:
        db.add(UserRole(user_id=target.id, role_id=role.id))
    db.commit()
    record_admin_action(
        db,
        actor_user_id=actor_user.id,
        actor_label=actor_user.email,
        action="role.assign",
        target_type="user",
        target_id=str(target.id),
        details={"role": role_name},
    )
    db.commit()
    return target, sorted(_role_names(db, target.id))


def revoke_role(db: Session, *, actor_user: User, target_user_id: UUID, role_name: str) -> tuple[User, list[str]]:
    actor_roles = _role_names(db, actor_user.id)
    target = db.get(User, target_user_id)
    role = db.scalar(select(Role).where(Role.name == role_name))
    if target is None or role is None:
        raise AdminProvisioningError("User or role not found.")
    if role_name in {"admin", "super_admin"} and "super_admin" not in actor_roles:
        raise AdminProvisioningError("Only a super administrator may revoke privileged roles.")
    if role_name == "super_admin" and target.email.lower() in {
        value.strip().lower() for value in get_settings().admin_emails.split(",") if value.strip()
    }:
        raise AdminProvisioningError("Allowlisted super administrator cannot be revoked through this endpoint.")
    db.execute(delete(UserRole).where(UserRole.user_id == target.id, UserRole.role_id == role.id))
    db.commit()
    record_admin_action(
        db,
        actor_user_id=actor_user.id,
        actor_label=actor_user.email,
        action="role.revoke",
        target_type="user",
        target_id=str(target.id),
        details={"role": role_name},
    )
    db.commit()
    return target, sorted(_role_names(db, target.id))


def provision_super_admin(db: Session, *, email: str) -> User:
    """Provision only an already-verified allowlisted account; intended for a controlled CLI."""
    if not _allowlisted_email(email):
        raise AdminProvisioningError("Email is not present in ADMIN_EMAILS.")
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    role = db.scalar(select(Role).where(Role.name == "super_admin"))
    if user is None or role is None:
        raise AdminProvisioningError("Create the ordinary account first and ensure migrations are applied.")
    if user.email_verified_at is None:
        raise AdminProvisioningError("Administrator email ownership must be verified first.")
    if db.scalar(select(UserRole).where(UserRole.user_id == user.id, UserRole.role_id == role.id)) is None:
        db.add(UserRole(user_id=user.id, role_id=role.id))
        db.commit()
    return user
