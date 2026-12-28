"""Tests for domain exceptions and FastAPI unified error handlers."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    register_exception_handlers,
)


class _Payload(BaseModel):
    quantity: int


def test_exception_handlers_format_domain_and_validation_errors() -> None:
    """Domain exceptions and validation errors return consistent JSON payloads."""
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/missing")
    def missing() -> None:
        raise NotFoundError("Asset not found")

    @app.get("/forbidden")
    def forbidden() -> None:
        raise ForbiddenError("Insufficient permissions")

    @app.get("/conflict")
    def conflict() -> None:
        raise ConflictError("Asset tag already exists")

    @app.post("/validate")
    def validate(body: _Payload) -> dict[str, int]:
        return {"quantity": body.quantity}

    client = TestClient(app)

    res_404 = client.get("/missing")
    assert res_404.status_code == 404
    assert res_404.json()["code"] == "not_found"
    assert res_404.json()["detail"] == "Asset not found"

    res_403 = client.get("/forbidden")
    assert res_403.status_code == 403
    assert res_403.json()["code"] == "forbidden"

    res_409 = client.get("/conflict")
    assert res_409.status_code == 409
    assert res_409.json()["code"] == "conflict"

    res_422 = client.post("/validate", json={"quantity": "not-an-int"})
    assert res_422.status_code == 422
    assert res_422.json()["code"] == "validation_error"
    assert res_422.json()["errors"][0]["field"] == "body.quantity"
