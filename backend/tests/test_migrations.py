"""Migrations must apply cleanly and be reversible."""

import os
import subprocess
import sys
from pathlib import Path

from app.core.config import Settings

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _alembic(*args: str, url: str) -> None:
    env = {**os.environ, "DATABASE_URL": url}
    subprocess.run(  # noqa: S603 — fixed command, test-only
        [sys.executable, "-m", "alembic", *args], cwd=BACKEND_DIR, env=env, check=True
    )


def test_upgrade_downgrade_upgrade(db_settings: Settings) -> None:
    url = str(db_settings.database_url)
    _alembic("upgrade", "head", url=url)
    _alembic("downgrade", "base", url=url)
    _alembic("upgrade", "head", url=url)
