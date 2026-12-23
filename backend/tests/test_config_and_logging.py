import json
import logging

import pytest

from app.core.logging import JsonFormatter, request_id_var
from tests.conftest import make_settings


def test_cors_origins_accept_comma_separated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test")
    settings = make_settings()
    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_product_defaults() -> None:
    settings = make_settings()
    assert settings.default_currency == "AED"
    assert settings.distance_unit == "km"


def test_json_log_line_contains_request_id_and_extras() -> None:
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "hello", None, None)
    record.status = 200
    token = request_id_var.set("rid-1")
    try:
        line = json.loads(JsonFormatter().format(record))
    finally:
        request_id_var.reset(token)
    assert line["msg"] == "hello"
    assert line["request_id"] == "rid-1"
    assert line["status"] == 200
    assert line["ts"].endswith("+00:00")  # UTC
