"""Provision an allowlisted, already email-verified Super Admin account.

Usage:
  python scripts/provision_super_admin.py admin@example.com

The account must already exist, must have a verified email, and the address
must be present in backend/.env as ADMIN_EMAILS. This script never creates a
password or prints credentials.
"""

import sys

from app.database import SessionLocal
from app.services.admin_service import AdminProvisioningError, provision_super_admin


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python scripts/provision_super_admin.py <verified-allowlisted-email>")
        return 2
    db = SessionLocal()
    try:
        user = provision_super_admin(db, email=sys.argv[1])
        print(f"Provisioned Super Admin role for {user.email}.")
        return 0
    except AdminProvisioningError as exc:
        db.rollback()
        print(f"Provisioning refused: {exc}")
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
