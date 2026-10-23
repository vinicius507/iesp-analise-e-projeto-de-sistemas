"""Criar usuários para autenticação.

Revision ID: 0001_usuarios
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001_usuarios"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nome", sa.String(125), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("senha_hash", sa.String(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_usuarios"),
    )
    op.create_index(
        "uq_usuarios_email_normalizado",
        "usuarios",
        [sa.text("lower(email)")],
        unique=True,
    )


def downgrade():
    op.drop_index("uq_usuarios_email_normalizado", table_name="usuarios")
    op.drop_table("usuarios")
