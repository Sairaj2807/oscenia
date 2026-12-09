"""Sign-in for website admins: its own token type, its own cookie, its own lockout.

* The token carries ``typ = "site-admin"`` and an audience no ERP token has, so the two systems
  reject each other's tokens whatever the signing key they share.
* The token travels in an HttpOnly, SameSite=Strict cookie scoped to this API's path. Scripts on
  the page cannot read it. Every change also needs a custom header, which a page on another site
  cannot send without a CORS pre-flight this API refuses.
* The admin is loaded from the database on every request: deactivating one, or changing their
  password (``token_version``), ends their session on the next click.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, Request, Response
from sqlalchemy import select

from app.core.config import get_settings
from app.core.errors import PermissionDenied
from app.core.security import AuthError
from app.core.throttle import Throttle
from app.db.session import SessionDep
from app.domain.site.models import SiteAdmin

COOKIE = "oscenia_site_admin"
AUDIENCE = "oscenia-site-admin"
TOKEN_TYPE = "site-admin"
SESSION_HOURS = 8
#: Every state-changing request must carry this header (see the module note).
CSRF_HEADER = "x-site-admin"

#: Five tries in five minutes, then fifteen minutes' pause: per account and per caller.
site_login_throttle = Throttle("siteadmin", limit=5, window_seconds=300, block_seconds=900)


def throttle_keys(request: Request, email: str) -> list[str]:
    client = request.client.host if request.client else "unknown"
    account = hashlib.sha256(email.strip().lower().encode()).hexdigest()[:32]
    return [f"email:{account}", f"ip:{client}"]


def issue_token(admin: SiteAdmin) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(admin.id),
        "typ": TOKEN_TYPE,
        "aud": AUDIENCE,
        "ver": admin.token_version,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=SESSION_HOURS)).timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=SESSION_HOURS * 3600,
        httponly=True,
        secure=get_settings().env == "production",
        samesite="strict",
        path="/api/v1/site-admin",
    )


def clear_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/api/v1/site-admin")


async def current_site_admin(request: Request, session: SessionDep) -> SiteAdmin:
    token = request.cookies.get(COOKIE)
    if not token:
        raise AuthError("Sign in to edit the website.")
    settings = get_settings()
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm], audience=AUDIENCE
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("That session has expired. Sign in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthError("That session is not valid.") from exc
    if payload.get("typ") != TOKEN_TYPE:
        raise AuthError("That session is not valid.")

    try:
        admin_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise AuthError("That session is not valid.") from exc
    admin = (
        await session.execute(select(SiteAdmin).where(SiteAdmin.id == admin_id))
    ).scalar_one_or_none()
    if admin is None or not admin.active or payload.get("ver") != admin.token_version:
        raise AuthError("That session is no longer valid. Sign in again.")

    if request.method not in ("GET", "HEAD", "OPTIONS") and not request.headers.get(CSRF_HEADER):
        raise PermissionDenied("Missing the site-admin header.", action="site_admin")
    return admin


CurrentSiteAdmin = Annotated[SiteAdmin, Depends(current_site_admin)]
