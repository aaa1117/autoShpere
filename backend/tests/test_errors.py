"""Every error must use the same JSON shape so the mobile app can handle it uniformly."""

from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.core.errors import BusinessRuleError, NotFoundError
from app.main import create_app
from tests.conftest import client_for, make_settings


class OdometerIn(BaseModel):
    value_km: float = Field(ge=0)


def _app_with_test_routes() -> FastAPI:
    app = create_app(make_settings())

    @app.get("/_test/not-found")
    async def not_found() -> None:
        raise NotFoundError("Vehicle not found.")

    @app.get("/_test/rule")
    async def rule() -> None:
        raise BusinessRuleError("Odometer cannot go down.")

    @app.post("/_test/validate")
    async def validate(body: OdometerIn) -> OdometerIn:
        return body

    @app.get("/_test/crash")
    async def crash() -> None:
        raise RuntimeError("secret internal detail")

    return app


@pytest.fixture
async def api() -> AsyncIterator[httpx.AsyncClient]:
    async with client_for(_app_with_test_routes(), raise_app_exceptions=False) as c:
        yield c


def _assert_error(response: httpx.Response, status: int, code: str) -> dict[str, object]:
    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert isinstance(error["message"], str)
    return error  # type: ignore[no-any-return]


async def test_unknown_route(api: httpx.AsyncClient) -> None:
    _assert_error(await api.get("/nope"), 404, "not_found")


async def test_app_errors(api: httpx.AsyncClient) -> None:
    err = _assert_error(await api.get("/_test/not-found"), 404, "not_found")
    assert err["message"] == "Vehicle not found."
    _assert_error(await api.get("/_test/rule"), 422, "business_rule_violation")


async def test_validation_error_lists_fields(api: httpx.AsyncClient) -> None:
    err = _assert_error(
        await api.post("/_test/validate", json={"value_km": -5}), 422, "validation_error"
    )
    assert err["details"][0]["loc"] == ["body", "value_km"]  # type: ignore[index]


async def test_unhandled_error_hides_internals(api: httpx.AsyncClient) -> None:
    response = await api.get("/_test/crash")
    _assert_error(response, 500, "internal_error")
    assert "secret" not in response.text
