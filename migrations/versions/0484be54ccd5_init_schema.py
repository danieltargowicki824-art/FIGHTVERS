"""init_schema

Revision ID: 0484be54ccd5
Revises: 
Create Date: 2026-12-28 20:03:20.415869

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from apps.api.db import Base
import apps.api.main  # noqa: F401


revision: str = '0484be54ccd5'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_DEFERRED_TABLES = {
    "challenges",
    "seasons",
    "season_entries",
    "season_fight_settlements",
    "fighter_physiology",
    "fighter_injuries",
    "training_sessions",
}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())
    tables = [
        table
        for table in Base.metadata.sorted_tables
        if table.name not in _DEFERRED_TABLES and table.name not in existing
    ]
    if tables:
        Base.metadata.create_all(bind=bind, tables=tables, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())
    tables = [
        table
        for table in reversed(Base.metadata.sorted_tables)
        if table.name not in _DEFERRED_TABLES and table.name in existing
    ]
    if tables:
        Base.metadata.drop_all(bind=bind, tables=tables, checkfirst=True)
