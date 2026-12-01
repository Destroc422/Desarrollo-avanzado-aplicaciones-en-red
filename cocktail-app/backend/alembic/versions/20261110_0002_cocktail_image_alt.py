"""Store editable alternative text for cocktail images."""

from alembic import op
from sqlalchemy import Column, String, inspect


revision = "20261110_0002"
down_revision = "20261103_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("cocktails")}
    if "image_alt" not in columns:
        op.add_column(
            "cocktails",
            Column("image_alt", String(240), nullable=False, server_default=""),
        )


def downgrade() -> None:
    op.drop_column("cocktails", "image_alt")
