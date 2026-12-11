"""Unit tests for the Azure Functions health endpoint."""

from __future__ import annotations

import json

import azure.functions as func

from function_app import health


def test_health_endpoint_returns_200_ok() -> None:
    request = func.HttpRequest(
        method="GET",
        url="http://localhost:7071/api/health",
        body=b"",
        headers={},
    )
    response = health(request)

    assert response.status_code == 200
    assert response.mimetype == "application/json"
    body = json.loads(response.get_body().decode("utf-8"))
    assert body == {"status": "ok", "service": "datavault-api"}
