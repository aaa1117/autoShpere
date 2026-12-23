"""Shared test fixtures.

Tests that need PostgreSQL use the `db_settings` fixture and are skipped when
TEST_DATABASE_URL is not set (CI and `make test` always set it).
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.core.config import Settings
from app.main import create_app

# Points at a port where nothing listens: lets us test "database down" behaviour.
UNREACHABLE_DB = "postgresql+asyncpg://nobody:nothing@127.0.0.1:1/none"


def make_settings(database_url: str = UNREACHABLE_DB, **overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "app_env": "test",
        "log_level": "WARNING",
        "database_url": database_url,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture
def db_settings() -> Settings:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set")
    return make_settings(url)


@asynccontextmanager
async def client_for(
    app: FastAPI, *, raise_app_exceptions: bool = True
) -> AsyncIterator[httpx.AsyncClient]:
    """HTTP client that runs the app's startup/shutdown (lifespan) around the test."""
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=raise_app_exceptions)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=transport, base_url="http://test") as client,
    ):
        yield client


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Client for an app whose database is unreachable (for tests that don't need it)."""
    async with client_for(create_app(make_settings())) as c:
        yield c
