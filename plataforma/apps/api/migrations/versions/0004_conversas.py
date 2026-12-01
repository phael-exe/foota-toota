"""As conversas do chat de cada pessoa (ADR 0015).

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "conversas",
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        # O id que o site manda em cada pergunta (o `threadId` do AG-UI): uma conversa por aba.
        sa.Column("thread_id", sa.Uuid(), nullable=False),
        sa.Column("titulo", sa.Text(), nullable=False),
        # A conversa inteira numa coluna: ela sempre é lida e escrita de uma vez. Só texto e o
        # vídeo da resposta (id, título, canal); nunca o resultado das ferramentas.
        sa.Column(
            "mensagens",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_conversas_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_conversas")),
        sa.UniqueConstraint("user_id", "thread_id", name=op.f("uq_conversas_user_id")),
    )
    # Atende a lista da pessoa (as mais recentes primeiro) e a chave estrangeira.
    op.create_index(
        "ix_conversas_user_id_updated_at",
        "conversas",
        ["user_id", sa.text("updated_at DESC")],
    )
    op.execute(
        "CREATE TRIGGER conversas_set_updated_at BEFORE UPDATE ON conversas"
        " FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )


def downgrade() -> None:
    op.drop_table("conversas")
