from alembic import context

from portfolio.db import Base, make_engine
from portfolio.settings import Settings


def run_migrations() -> None:
    settings = context.config.attributes.get("settings") or Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    engine = make_engine(settings.database_url)
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=Base.metadata, render_as_batch=True
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
