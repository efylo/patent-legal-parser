from pathlib import Path
import sqlite3

from alembic import command
from alembic.config import Config


BASELINE_REVISION = "0001_create_documents"


def upgrade_database(database_path: Path, backend_root: Path) -> None:
    """Apply pending migrations and baseline databases created before Alembic."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "database" / "migrations"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_path.resolve()}")

    if _is_pre_alembic_database(database_path):
        command.stamp(config, BASELINE_REVISION)

    command.upgrade(config, "head")


def _is_pre_alembic_database(database_path: Path) -> bool:
    if not database_path.exists():
        return False

    with sqlite3.connect(database_path) as connection:
        table_names = {
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
    return "documents" in table_names and "alembic_version" not in table_names
