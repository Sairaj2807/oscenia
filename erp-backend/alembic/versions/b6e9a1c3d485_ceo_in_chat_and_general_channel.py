"""put the CEO into the workspace and open a company #general channel

Team Chat needs a workspace persona; a CEO login had none, so the CEO saw "You are not in the
workspace yet" and could not make groups. Active CEO logins without one become the workspace PM
(who may create company channels and groups), and the company gets a #general channel that every
workspace member can open. Nothing changes for anyone who already has a persona.

Revision ID: b6e9a1c3d485
Revises: a5d8f0b2c374
Create Date: 2026-12-31 00:10:00.000000
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b6e9a1c3d485"
down_revision: str | None = "a5d8f0b2c374"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

GENERAL_KEY = "company-general"


def upgrade() -> None:
    conn = op.get_bind()

    ceos = conn.execute(
        sa.text(
            "SELECT id FROM users WHERE role::text = 'ceo' AND active "
            "AND workspace_role IS NULL ORDER BY created_at, id"
        )
    ).fetchall()
    for (user_id,) in ceos:
        n = conn.execute(sa.text("SELECT nextval('member_no_seq')")).scalar_one()
        conn.execute(
            sa.text(
                "UPDATE users SET workspace_role = 'pm', "
                "member_no = COALESCE(member_no, :no) WHERE id = :id"
            ),
            {"no": f"M-{n:02d}", "id": user_id},
        )

    has_general = conn.execute(
        sa.text(
            "SELECT 1 FROM chat_channels WHERE project_id IS NULL AND NOT is_dm "
            "AND archived_at IS NULL AND lower(name) = 'general'"
        )
    ).first()
    # Only on a database that already has people: a brand-new, empty one is filled by the seed.
    has_users = conn.execute(sa.text("SELECT 1 FROM users LIMIT 1")).first()
    if has_general is None and has_users is not None:
        conn.execute(
            sa.text(
                "INSERT INTO chat_channels (id, key, project_id, name, topic, access, divisions, "
                "listed, is_dm, rev) VALUES (:id, :key, NULL, 'general', :topic, 'project', "
                "'{}', true, false, 0)"
            ),
            {
                "id": uuid.uuid4(),
                "key": GENERAL_KEY,
                "topic": "Everyone at Oscenia: announcements and general chat",
            },
        )


def downgrade() -> None:
    # The persona and the channel may already hold messages and history; leave them in place.
    pass
