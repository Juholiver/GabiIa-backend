"""add_hashed_password_to_users

Adiciona o campo hashed_password à tabela users para autenticação JWT.

Revision ID: 0003_add_hashed_password
Revises: 0002_add_notification_sent
Create Date: 2026-12-25 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003_add_hashed_password"
down_revision: str | None = "0002_add_notification_sent"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("hashed_password", sa.String(length=255), nullable=False, server_default=""),
    )
    # Remover o server_default após adicionar (para não deixar default no banco)
    op.alter_column("users", "hashed_password", server_default=None)


def downgrade() -> None:
    op.drop_column("users", "hashed_password")
