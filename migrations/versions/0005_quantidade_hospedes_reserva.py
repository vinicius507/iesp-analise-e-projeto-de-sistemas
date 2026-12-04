"""Guardar a quantidade de hóspedes da reserva.

Revision ID: 0005_quantidade_hospedes_reserva
Revises: 0004_catalogo_inicial
"""

from collections.abc import Sequence
from pathlib import Path

from alembic import op

revision: str = "0005_quantidade_hospedes_reserva"
down_revision: str | Sequence[str] | None = "0004_catalogo_inicial"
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
