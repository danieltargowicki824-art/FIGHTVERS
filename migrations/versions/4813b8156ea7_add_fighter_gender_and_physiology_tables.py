"""add fighter gender and physiology tables

Revision ID: 4813b8156ea7
Revises: 71608fcc3114
"""
from alembic import op
import sqlalchemy as sa

revision = "4813b8156ea7"
down_revision = "71608fcc3114"
branch_labels = None
depends_on = None


def _has_column(bind, table_name: str, column_name: str) -> bool:
    dialect = bind.dialect.name
    if dialect == "sqlite":
        rows = bind.exec_driver_sql(f"PRAGMA table_info({table_name})").fetchall()
        return any(r[1] == column_name for r in rows)
    res = bind.exec_driver_sql(
        "SELECT 1 FROM information_schema.columns WHERE table_name = :t AND column_name = :c",
        {"t": table_name, "c": column_name},
    ).first()
    return res is not None


def _has_table(bind, table_name: str) -> bool:
    insp = sa.inspect(bind)
    return insp.has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _has_column(bind, "fighters", "gender"):
        with op.batch_alter_table("fighters", schema=None) as batch_op:
            batch_op.add_column(
                sa.Column("gender", sa.String(length=10), nullable=False, server_default="MALE")
            )
            batch_op.create_index("ix_fighters_gender", ["gender"], unique=False)

    if not _has_table(bind, "fighter_physiology"):
        op.create_table(
            "fighter_physiology",
            sa.Column("fighter_id", sa.Integer(), sa.ForeignKey("fighters.id"), primary_key=True, nullable=False),
            sa.Column("stamina_current", sa.Float(), nullable=False, server_default="100.0"),
            sa.Column("stamina_max", sa.Float(), nullable=False, server_default="100.0"),
            sa.Column("bonus_stamina_capacity", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("last_stamina_tick_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("fatigue", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("conditioning", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("exp", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("technical_skill", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("strength_skill", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("speed_skill", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("endurance_skill", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("mental_skill", sa.Float(), nullable=False, server_default="10.0"),
        )

    if not _has_table(bind, "fighter_injuries"):
        op.create_table(
            "fighter_injuries",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("fighter_id", sa.Integer(), sa.ForeignKey("fighters.id"), nullable=False),
            sa.Column("body_part", sa.String(length=16), nullable=False),
            sa.Column("severity", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="ACTIVE"),
            sa.Column("remaining_seconds", sa.Integer(), nullable=False, server_default="300"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("healed_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_fighter_injuries_fighter_id", "fighter_injuries", ["fighter_id"], unique=False)
        op.create_index("ix_fighter_injuries_body_part", "fighter_injuries", ["body_part"], unique=False)

    if not _has_table(bind, "training_sessions"):
        op.create_table(
            "training_sessions",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("fighter_id", sa.Integer(), sa.ForeignKey("fighters.id"), nullable=False),
            sa.Column("training_type", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="IN_PROGRESS"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("duration_seconds", sa.Integer(), nullable=False),
            sa.Column("stamina_cost", sa.Float(), nullable=False),
            sa.Column("fatigue_delta", sa.Float(), nullable=False),
            sa.Column("exp_gain", sa.Integer(), nullable=False),
            sa.Column("injury_triggered", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("idempotency_key", sa.String(length=128), nullable=False),
            sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint("idempotency_key", name="uq_training_idempotency"),
        )
        op.create_index("ix_training_sessions_fighter_id", "training_sessions", ["fighter_id"], unique=False)
        op.create_index("ix_training_sessions_training_type", "training_sessions", ["training_type"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()

    if _has_table(bind, "training_sessions"):
        op.drop_index("ix_training_sessions_training_type", table_name="training_sessions")
        op.drop_index("ix_training_sessions_fighter_id", table_name="training_sessions")
        op.drop_table("training_sessions")

    if _has_table(bind, "fighter_injuries"):
        op.drop_index("ix_fighter_injuries_body_part", table_name="fighter_injuries")
        op.drop_index("ix_fighter_injuries_fighter_id", table_name="fighter_injuries")
        op.drop_table("fighter_injuries")

    if _has_table(bind, "fighter_physiology"):
        op.drop_table("fighter_physiology")

    if _has_column(bind, "fighters", "gender"):
        with op.batch_alter_table("fighters", schema=None) as batch_op:
            batch_op.drop_index("ix_fighters_gender")
            batch_op.drop_column("gender")
