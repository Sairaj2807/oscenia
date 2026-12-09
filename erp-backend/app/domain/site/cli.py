"""Create or reset a website admin from the server's terminal.

    python -m app.domain.site.cli create-admin someone@example.com "Their Name"
    python -m app.domain.site.cli set-password someone@example.com
    python -m app.domain.site.cli disable someone@example.com

The password is typed at a hidden prompt (or piped in on stdin) and goes nowhere but the
database, as an argon2 hash. It is never an argument, so it is not in the shell history or the
process list, and never in a file.
"""

from __future__ import annotations

import asyncio
import getpass
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import dispose_engine, get_sessionmaker
from app.domain.site.models import SiteAdmin

MIN_LENGTH = 12


def _password() -> str:
    first = (
        getpass.getpass("New password: ")
        if sys.stdin.isatty()
        else sys.stdin.readline().rstrip("\n")
    )
    if len(first) < MIN_LENGTH:
        sys.exit(f"The password must be at least {MIN_LENGTH} characters.")
    if sys.stdin.isatty() and getpass.getpass("Again: ") != first:
        sys.exit("The two passwords differ.")
    return first


async def _run(command: str, email: str, name: str) -> None:
    email = email.strip().lower()
    async with get_sessionmaker()() as session:
        admin = (
            await session.execute(select(SiteAdmin).where(SiteAdmin.email == email))
        ).scalar_one_or_none()
        if command == "create-admin":
            if admin is not None:
                sys.exit(f"{email} already exists. Use set-password to change the password.")
            session.add(
                SiteAdmin(email=email, full_name=name, password_hash=hash_password(_password()))
            )
            print(f"Created website admin {email}.")
        elif admin is None:
            sys.exit(f"No website admin {email}.")
        elif command == "set-password":
            admin.password_hash = hash_password(_password())
            admin.token_version += 1  # signs out every open session
            admin.active = True
            print(f"Password changed for {email}; their open sessions have ended.")
        elif command == "disable":
            admin.active = False
            admin.token_version += 1
            print(f"{email} can no longer sign in.")
        await session.commit()
    await dispose_engine()


def main() -> None:
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in {"create-admin", "set-password", "disable"}:
        sys.exit(__doc__)
    asyncio.run(_run(args[0], args[1], args[2] if len(args) > 2 else ""))


if __name__ == "__main__":
    main()
