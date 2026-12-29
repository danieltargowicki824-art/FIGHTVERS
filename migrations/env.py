from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

from apps.api.db import Base, DATABASE_URL
from apps.api.modules.physiology import models as physiology_models  # noqa: F401
from apps.api.modules.auth import models as _auth_models  # noqa: F401
from apps.api.modules.fighters import models as _fighter_models  # noqa: F401
from apps.api.modules.fights import models as _fight_models  # noqa: F401
from apps.api.modules.challenges import models as _challenge_models  # noqa: F401
from apps.api.modules.seasons import models as _season_models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

import os
env_url = os.getenv("DATABASE_URL") or config.get_main_option("sqlalchemy.url") or DATABASE_URL
config.set_main_option("sqlalchemy.url", env_url)
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()