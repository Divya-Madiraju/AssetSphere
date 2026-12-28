"""Tests for structured JSON logging and request correlation middleware."""

import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.logging import (
    RequestIdFilter,
    RequestLoggingMiddleware,
    request_id_ctx,
    setup_logging,
)


def test_request_id_filter_injects_context_value() -> None:
    """Log records receive the active request_id from contextvars."""
    token = request_id_ctx.set("req-test-123")
    try:
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="hello",
            args=(),
            exc_info=None,
        )
        assert RequestIdFilter().filter(record) is True
        assert getattr(record, "request_id", None) == "req-test-123"
    finally:
        request_id_ctx.reset(token)


def test_request_logging_middleware_propagates_request_id() -> None:
    """Middleware preserves incoming X-Request-ID or generates a UUID."""
    setup_logging(debug=False)
    app = FastAPI()
    app.add_middleware(RequestLoggingMiddleware)

    @app.get("/ping")
    def ping() -> dict[str, str]:
        return {"status": "ok"}

    client = TestClient(app)
    res_custom = client.get("/ping", headers={"X-Request-ID": "custom-trace-99"})
    assert res_custom.status_code == 200
    assert res_custom.headers["X-Request-ID"] == "custom-trace-99"

    res_auto = client.get("/ping")
    assert res_auto.status_code == 200
    assert len(res_auto.headers["X-Request-ID"]) >= 32
