import httpx

from app.core.config import Settings
from app.main import create_app
from tests.conftest import client_for, make_settings


async def test_liveness_ok_without_database(client: httpx.AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": None}


async def test_readiness_reports_unavailable_database(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}


async def test_readiness_ok_with_database(db_settings: Settings) -> None:
    async with client_for(create_app(db_settings)) as client:
        response = await client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_docs_disabled_in_production() -> None:
    async with client_for(create_app(make_settings(app_env="production"))) as client:
        assert (await client.get("/docs")).status_code == 404
        assert (await client.get("/openapi.json")).status_code == 404
