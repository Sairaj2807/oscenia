"""website: four event categories, event videos, editable logos and testimonials, inquiries

* ``portfolio_projects.event_type`` now indexes the four categories (Event Management &
  Production, Brand Activation & Experiences, Creative & Content Production, Talent &
  Entertainment). The old list had six entries; Brand Experience (1) keeps its place and every
  other old entry (Corporate, Executive Gathering, Gala, Conference, Other) joins Event Management.
* ``portfolio_projects.video_key``: the event's video.
* ``client_logos``: the client and sponsor strip on the Home page.
* ``testimonials``: the Home page quotes, seeded with the three the site has always shown.
* ``site_inquiries``: every Start Your Event form, saved before any email is attempted.

Revision ID: y3b6d8f0a152
Revises: x2a5c7e9f041
Create Date: 2026-12-10 12:00:00.000000
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "y3b6d8f0a152"
down_revision: str | None = "x2a5c7e9f041"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_QUOTE_A_EN = (
    "They completely nailed the atmosphere. From the music to the lighting, every single detail "
    "clicked — our partners haven’t stopped talking about it since."
)
_QUOTE_A_ID = (
    "Mereka benar-benar menciptakan atmosfer yang sempurna. Dari musik hingga pencahayaan, setiap "
    "detail terasa pas — mitra kami tak henti membicarakannya sejak saat itu."
)
_QUOTE_B_EN = (
    "Oscenia didn’t just execute our annual gala, they crafted an immersive journey that "
    "completely elevated our brand’s presence. The attention to detail and atmosphere were simply "
    "unmatched."
)
_QUOTE_B_ID = (
    "Oscenia tidak sekadar menyelenggarakan gala tahunan kami, mereka merancang perjalanan "
    "imersif yang benar-benar mengangkat kehadiran merek kami. Perhatian pada detail dan "
    "atmosfernya sungguh tak tertandingi."
)
SEED_TESTIMONIALS = [
    (_QUOTE_A_EN, _QUOTE_A_ID),
    (_QUOTE_B_EN, _QUOTE_B_ID),
    (_QUOTE_A_EN, _QUOTE_A_ID),
]


def _created_at() -> sa.Column:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )


def upgrade() -> None:
    op.add_column(
        "portfolio_projects", sa.Column("video_key", sa.String(length=200), nullable=True)
    )
    # Old list: 0 Corporate, 1 Brand Experience, 2 Executive, 3 Gala, 4 Conference, 5 Other.
    op.execute("UPDATE portfolio_projects SET event_type = 0 WHERE event_type <> 1")

    op.create_table(
        "client_logos",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("logo_key", sa.String(length=200), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("published", sa.Boolean(), server_default="true", nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_client_logos")),
    )
    testimonials = op.create_table(
        "testimonials",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quote_en", sa.Text(), nullable=False),
        sa.Column("quote_id", sa.Text(), server_default="", nullable=False),
        sa.Column("author", sa.String(length=120), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("published", sa.Boolean(), server_default="true", nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_testimonials")),
    )
    op.bulk_insert(
        testimonials,
        [
            {
                "id": uuid.uuid4(),
                "quote_en": en,
                "quote_id": idn,
                "author": "Company Name",
                "position": i,
                "published": True,
            }
            for i, (en, idn) in enumerate(SEED_TESTIMONIALS)
        ],
    )
    op.create_table(
        "site_inquiries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=254), server_default="", nullable=False),
        sa.Column("company", sa.String(length=120), server_default="", nullable=False),
        sa.Column("phone", sa.String(length=60), server_default="", nullable=False),
        sa.Column("event_type", sa.String(length=80), server_default="", nullable=False),
        sa.Column("guests", sa.String(length=20), server_default="", nullable=False),
        sa.Column("event_date", sa.String(length=20), server_default="", nullable=False),
        sa.Column("details", sa.Text(), server_default="", nullable=False),
        sa.Column("emailed", sa.Boolean(), server_default="false", nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_site_inquiries")),
    )


def downgrade() -> None:
    op.drop_table("site_inquiries")
    op.drop_table("testimonials")
    op.drop_table("client_logos")
    op.drop_column("portfolio_projects", "video_key")
