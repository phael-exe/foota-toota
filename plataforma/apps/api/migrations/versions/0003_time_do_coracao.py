"""O time do coração de cada usuário.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # O id do time na plataforma (o slug, ADR 0009). Sem chave estrangeira: os times não moram no
    # banco, e a API confere o id antes de gravar.
    op.add_column("users", sa.Column("time_do_coracao", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "time_do_coracao")
