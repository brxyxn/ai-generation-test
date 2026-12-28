from pathlib import Path

from alembic import command
from alembic.config import Config

ROOT = Path(__file__).parents[2]


def test_migrations_match_models(tmp_path: Path) -> None:
    config = Config(ROOT / "alembic.ini")
    config.set_main_option("sqlalchemy.url", f"sqlite:///{tmp_path / 'migrations.db'}")
    command.upgrade(config, "head")
    command.check(config)  # raises if a model change has no migration
    command.downgrade(config, "base")
