"""Sending the Start Your Event inquiry by email.

Plain SMTP with STARTTLS (or SSL on port 465). The password comes from the server's environment
(``SMTP_PASSWORD``), never from the repository. A blank host means "not configured": the inquiry
is saved and the caller learns nothing was sent.
"""

from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from app.core.config import get_settings

TIMEOUT_SECONDS = 15


def recipients() -> list[str]:
    return [a.strip() for a in get_settings().inquiry_to.split(",") if a.strip()]


def configured() -> bool:
    s = get_settings()
    return bool(s.smtp_host and s.smtp_user and s.smtp_password and recipients())


def _clean(value: str) -> str:
    """Header values must be one line: a visitor must not be able to add headers."""
    return " ".join(value.split())


def send_inquiry(*, subject: str, body: str, reply_to: str | None) -> None:
    """Blocking: call from a worker thread. Raises on any failure."""
    s = get_settings()
    msg = EmailMessage()
    msg["Subject"] = _clean(subject)
    msg["From"] = formataddr(("Oscenia website", s.smtp_user))
    msg["To"] = ", ".join(recipients())
    if reply_to:
        msg["Reply-To"] = _clean(reply_to)
    msg.set_content(body)
    context = ssl.create_default_context()
    if s.smtp_port == 465:
        with smtplib.SMTP_SSL(
            s.smtp_host, s.smtp_port, timeout=TIMEOUT_SECONDS, context=context
        ) as c:
            c.login(s.smtp_user, s.smtp_password)
            c.send_message(msg)
        return
    with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=TIMEOUT_SECONDS) as c:
        c.starttls(context=context)
        c.login(s.smtp_user, s.smtp_password)
        c.send_message(msg)
