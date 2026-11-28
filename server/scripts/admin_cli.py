#!/usr/bin/env python3
"""
Kultura Admin Management CLI Tool
Enables administrators to create accounts, reset passwords, and manage roles
directly via terminal commands without needing browser or database access.

Usage:
  python server/scripts/admin_cli.py set-password --email admin@example.com --password NewSecurePass123!
  python server/scripts/admin_cli.py create-admin --username admin --email admin@example.com
  python server/scripts/admin_cli.py list-users
"""

import sys
import os
import argparse
import asyncio
from pathlib import Path

# Add server directory to Python path
SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from database import async_session_factory
from models import UserModel
from services.auth import hash_password
from sqlalchemy import select


async def execute_password_reset(email_or_username: str, new_password: str) -> bool:
    """Reset the password for a user identified by email or username."""
    if len(new_password) < 8:
        print("❌ Error: Password must be at least 8 characters long.")
        return False

    async with async_session_factory() as session:
        query = email_or_username.strip().lower()
        stmt = select(UserModel).where((UserModel.email == query) | (UserModel.username == query))
        res = await session.execute(stmt)
        user = res.scalar_one_or_none()

        if not user:
            print(f"❌ Error: User '{email_or_username}' not found.")
            return False

        user.hashed_password = hash_password(new_password)
        user.must_change_password = False
        await session.commit()
        print(f"✅ Successfully updated password for {user.username} ({user.email}).")
        return True


async def execute_create_admin(username: str, email: str, password: str) -> bool:
    """Create a new Admin account."""
    if len(password) < 8:
        print("❌ Error: Password must be at least 8 characters long.")
        return False

    async with async_session_factory() as session:
        # Check if already exists
        clean_email = email.strip().lower()
        clean_username = username.strip().lower()
        stmt = select(UserModel).where((UserModel.email == clean_email) | (UserModel.username == clean_username))
        res = await session.execute(stmt)
        existing = res.scalar_one_or_none()

        if existing:
            print(f"❌ Error: User '{clean_username}' or '{clean_email}' already exists.")
            return False

        new_admin = UserModel(
            username=clean_username,
            email=clean_email,
            hashed_password=hash_password(password),
            role="admin",
            is_active=True,
            must_change_password=False,
        )
        session.add(new_admin)
        await session.commit()
        print(f"✅ Successfully created Admin account: {new_admin.username} ({new_admin.email}).")
        return True


async def execute_list_users() -> None:
    """List all accounts, roles, and status."""
    async with async_session_factory() as session:
        stmt = select(UserModel).order_by(UserModel.created_at)
        res = await session.execute(stmt)
        users = res.scalars().all()

        print("\n" + "=" * 70)
        print(f"{'USERNAME':<20} {'EMAIL':<30} {'ROLE':<10} {'ACTIVE'}")
        print("=" * 70)
        for u in users:
            print(f"{u.username:<20} {u.email:<30} {u.role:<10} {str(u.is_active)}")
        print("=" * 70 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Kultura Admin CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # set-password
    sp_parser = subparsers.add_parser("set-password", help="Set a user or admin password")
    sp_parser.add_argument("--email", "-e", required=True, help="User email or username")
    sp_parser.add_argument("--password", "-p", required=True, help="New password")

    # create-admin
    ca_parser = subparsers.add_parser("create-admin", help="Create a new Admin account")
    ca_parser.add_argument("--username", "-u", required=True, help="Admin username")
    ca_parser.add_argument("--email", "-e", required=True, help="Admin email")
    ca_parser.add_argument("--password", "-p", required=True, help="Admin password")

    # list-users
    subparsers.add_parser("list-users", help="List all registered accounts")

    args = parser.parse_args()

    if args.command == "set-password":
        asyncio.run(execute_password_reset(args.email, args.password))
    elif args.command == "create-admin":
        asyncio.run(execute_create_admin(args.username, args.email, args.password))
    elif args.command == "list-users":
        asyncio.run(execute_list_users())


if __name__ == "__main__":
    main()
