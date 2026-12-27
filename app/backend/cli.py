from __future__ import annotations

import argparse
import getpass
import sys

from sqlalchemy import select

from .db import SessionLocal
from .main import STAFF_ROLES, issue_staff_account, reset_staff_password
from .models import User


def read_password(use_stdin: bool) -> str:
    if use_stdin:
        password = sys.stdin.readline().rstrip("\r\n")
        if not password:
            raise SystemExit("Password is required")
    else:
        password = getpass.getpass("Password: ")
        confirmation = getpass.getpass("Confirm password: ")
        if password != confirmation:
            raise SystemExit("Passwords do not match")
    if len(password) < 12:
        raise SystemExit("Password must be at least 12 characters")
    return password


def bootstrap_admin(username: str, display_name: str, password: str) -> None:
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.username == username.lower()))
        if existing:
            raise SystemExit(f"Account {username} already exists")
        user = issue_staff_account(db, username, display_name, "admin", password, None)
        db.commit()
        print(f"Created active administrator: {user.username}")
        print("You can now log in with the username and password.")


def reset_password(username: str, password: str) -> None:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == username.lower()))
        if not user or user.role not in STAFF_ROLES:
            raise SystemExit(f"Staff account not found: {username}")
        revoked = reset_staff_password(db, user, password, None, "cli")
        db.commit()
        print(f"Password reset for {user.username}. Revoked {revoked} active session(s).")


def main() -> None:
    parser = argparse.ArgumentParser(description="LeaseGuard database account tools")
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("bootstrap-admin")
    admin.add_argument("--username", required=True)
    admin.add_argument("--display-name", required=True)
    admin.add_argument("--password-stdin", action="store_true")
    reset = sub.add_parser("reset-password")
    reset.add_argument("--username", required=True)
    reset.add_argument("--password-stdin", action="store_true")
    worker = sub.add_parser("worker")
    worker.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if args.command == "bootstrap-admin":
        bootstrap_admin(args.username, args.display_name, read_password(args.password_stdin))
    elif args.command == "reset-password":
        reset_password(args.username, read_password(args.password_stdin))
    elif args.command == "worker":
        from .mvp_service import process_one, worker_loop

        if args.once:
            with SessionLocal() as db:
                processed = process_one(db)
                print("Processed one job." if processed else "No queued jobs.")
        else:
            try:
                worker_loop()
            except KeyboardInterrupt:
                print("Worker stopped.")


if __name__ == "__main__":
    main()
