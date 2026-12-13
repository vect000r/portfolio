from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from portfolio.db import make_engine
from portfolio.settings import REPO_ROOT


def test_migrations_match_the_models_and_reverse(settings, monkeypatch):
    monkeypatch.setenv("PORTFOLIO_DATA_DIR", str(settings.data_dir))
    config = Config(REPO_ROOT / "server" / "alembic.ini")

    command.upgrade(config, "head")
    command.check(config)
    command.downgrade(config, "base")

    engine = make_engine(settings.database_url)
    assert inspect(engine).get_table_names() == ["alembic_version"]
    engine.dispose()

    command.upgrade(config, "head")
