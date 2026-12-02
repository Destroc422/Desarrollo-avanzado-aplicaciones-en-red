"""Adopt the current application schema and safely upgrade legacy SQLite."""

from alembic import op

from app.database.migrations import upgrade_existing_sqlite_connection
from app.database.session import Base
from app import models  # noqa: F401  # Register the SQLAlchemy models in Base.metadata.


revision = "20261103_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    connection = op.get_bind()
    if connection.dialect.name == "sqlite":
        upgrade_existing_sqlite_connection(connection)
        return
    Base.metadata.create_all(bind=connection)


def downgrade() -> None:
    # This baseline may adopt a pre-existing SQLite database. Dropping its tables
    # would destroy user data, so reversal must be performed from a verified backup.
    raise RuntimeError(
        "El esquema base puede adoptar datos existentes y no se puede revertir "
        "de forma segura. Restaura una copia de seguridad verificada."
    )
