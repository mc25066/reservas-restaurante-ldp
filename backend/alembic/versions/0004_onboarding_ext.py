"""Campos extendidos: direccion, acepta_reservas_externas, mesa turnos/etiquetas,
calendario mesas_deshabilitadas.

Revision ID: 0004
Revises: 0003
Create Date: 2026-05-25

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("restaurant") as batch_op:
        batch_op.add_column(sa.Column("direccion", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "acepta_reservas_externas",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("1"),
            )
        )

    with op.batch_alter_table("mesa") as batch_op:
        batch_op.add_column(sa.Column("turnos_config", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("etiquetas", sa.Text(), nullable=True))

    with op.batch_alter_table("calendar_day") as batch_op:
        batch_op.add_column(sa.Column("mesas_deshabilitadas", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("calendar_day") as batch_op:
        batch_op.drop_column("mesas_deshabilitadas")

    with op.batch_alter_table("mesa") as batch_op:
        batch_op.drop_column("etiquetas")
        batch_op.drop_column("turnos_config")

    with op.batch_alter_table("restaurant") as batch_op:
        batch_op.drop_column("acepta_reservas_externas")
        batch_op.drop_column("direccion")
