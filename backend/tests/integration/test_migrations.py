from alembic import command
from alembic.config import Config


def test_migrations_match_models(migrated_url: str, alembic_config: Config) -> None:
    command.check(alembic_config)  # Raises if a model changed without a migration.


def test_migrations_can_be_undone(migrated_url: str, alembic_config: Config) -> None:
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
