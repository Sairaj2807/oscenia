"""website admin accounts and the editable portfolio

``site_admins`` are the people who may edit the website; they are separate from the ERP's users.
``portfolio_projects`` and ``portfolio_images`` hold the Services page tiles and case pages, seeded
with the six projects the site has always shown (same photographs, same placeholder text), so
nothing changes on the page until an admin edits it.

Revision ID: x2a5c7e9f041
Revises: w1f4b6d8e930
Create Date: 2026-12-09 10:30:00.000000
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "x2a5c7e9f041"
down_revision: str | None = "w1f4b6d8e930"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INTRO_EN = "Short introduction / explanation about the event and also the impact of the event."
BODY_EN = (
    "The full story of the event will sit here: the brief, the idea behind it, how the day ran "
    "for guests, and what it achieved for the brand."
)
INTRO_ID = "Pengantar / penjelasan singkat tentang acara dan juga dampak dari acara tersebut."
BODY_ID = (
    "Kisah lengkap acara akan ditampilkan di sini: brief, gagasan di baliknya, bagaimana hari "
    "itu berjalan bagi tamu, dan apa yang dicapainya bagi merek."
)
# slug, client, event type index (site's contact.eventTypes), tile photograph number
SEED = [
    ("brand-a", "Brand A", 1, 1),
    ("brand-b", "Brand B", 1, 2),
    ("brand-c", "Brand C", 0, 3),
    ("brand-d", "Brand D", 4, 4),
    ("brand-e", "Brand E", 3, 5),
    ("brand-f", "Brand F", 1, 6),
]


def upgrade() -> None:
    op.create_table(
        "site_admins",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column("active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("token_version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_site_admins")),
        sa.UniqueConstraint("email", name=op.f("uq_site_admins_email")),
    )
    projects = op.create_table(
        "portfolio_projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column("client", sa.String(length=80), nullable=False),
        sa.Column("event_type", sa.SmallInteger(), nullable=False),
        sa.Column("logo_key", sa.String(length=200), nullable=True),
        sa.Column("tile_key", sa.String(length=200), nullable=False),
        sa.Column("hero_key", sa.String(length=200), nullable=True),
        sa.Column("intro_en", sa.Text(), nullable=False),
        sa.Column("body_en", sa.Text(), nullable=False),
        sa.Column("intro_id", sa.Text(), nullable=False),
        sa.Column("body_id", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("published", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_portfolio_projects")),
        sa.UniqueConstraint("slug", name=op.f("uq_portfolio_projects_slug")),
    )
    images = op.create_table(
        "portfolio_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("storage_key", sa.String(length=200), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["portfolio_projects.id"],
            name=op.f("fk_portfolio_images_project_id_portfolio_projects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_portfolio_images")),
    )
    op.create_index(op.f("ix_portfolio_images_project_id"), "portfolio_images", ["project_id"])

    for position, (slug, client, kind, photo) in enumerate(SEED):
        pid = uuid.uuid4()
        op.bulk_insert(
            projects,
            [
                {
                    "id": pid,
                    "slug": slug,
                    "client": client,
                    "event_type": kind,
                    "logo_key": None,
                    "tile_key": f"/services/event-{photo}.webp",
                    "hero_key": None,
                    "intro_en": INTRO_EN,
                    "body_en": BODY_EN,
                    "intro_id": INTRO_ID,
                    "body_id": BODY_ID,
                    "position": position,
                    "published": True,
                }
            ],
        )
        op.bulk_insert(
            images,
            [
                {
                    "id": uuid.uuid4(),
                    "project_id": pid,
                    "storage_key": f"/services/event-{n}.webp",
                    "position": n - 1,
                }
                for n in range(1, 7)
            ],
        )


def downgrade() -> None:
    op.drop_index(op.f("ix_portfolio_images_project_id"), table_name="portfolio_images")
    op.drop_table("portfolio_images")
    op.drop_table("portfolio_projects")
    op.drop_table("site_admins")
