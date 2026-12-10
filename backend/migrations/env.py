"""Alembic environment."""

from alembic import context

from archon.adapters.db.models import Base
from archon.adapters.db.session import make_engine
from archon.settings import load_settings

url = load_settings().env.database_url.get_secret_value()

if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with make_engine(url).connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
