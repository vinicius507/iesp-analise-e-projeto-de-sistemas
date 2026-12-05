"""Cadastrar as imagens prontas da aparência.

Revision ID: 0008_imagens_prontas
Revises: 0007_aparencia_usuario
"""

from collections.abc import Sequence
from pathlib import Path

from alembic import op

revision: str = "0008_imagens_prontas"
down_revision: str | Sequence[str] | None = "0007_aparencia_usuario"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# For statements that cannot run in a transaction, such as
# CREATE INDEX CONCURRENTLY, split the SQL and run that part inside
# `with op.get_context().autocommit_block():`.
# `op.execute` parses the SQL with `text()`: escape `:name` inside literals.
REVISION = Path(__file__)


def upgrade() -> None:
    op.execute(REVISION.with_suffix(".up.sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(REVISION.with_suffix(".down.sql").read_text(encoding="utf-8"))
