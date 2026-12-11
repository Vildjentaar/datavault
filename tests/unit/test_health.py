"""Unit tests for the Azure Functions health endpoint."""

from __future__ import annotations

import json

import azure.functions as func
import pytest

import function_app
from function_app import health


def _request(query: str = "") -> func.HttpRequest:
    params = {}
    if query:
        key, _, value = query.partition("=")
        params[key] = value
    return func.HttpRequest(
        method="GET",
        url=f"http://localhost:7071/api/health?{query}",
        body=b"",
        headers={},
        params=params,
    )


def test_health_endpoint_returns_200_ok() -> None:
    response = health(_request())

    assert response.status_code == 200
    assert response.mimetype == "application/json"
    body = json.loads(response.get_body().decode("utf-8"))
    assert body == {"status": "ok", "service": "datavault-api"}


def test_deep_health_reports_dependencies_without_secret_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    marker = "never-return-this-value"
    monkeypatch.setattr(
        function_app,
        "_aws_credentials",
        lambda: {"aws_access_key_id": marker, "aws_secret_access_key": marker},
    )
    monkeypatch.setattr(function_app, "_query_health_record", lambda credentials: None)

    response = health(_request("deep=1"))

    assert response.status_code == 200
    raw_body = response.get_body().decode("utf-8")
    assert marker not in raw_body
    assert json.loads(raw_body)["checks"] == {"keyVault": "ok", "aws": "ok"}


def test_deep_health_degrades_when_vault_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _fail() -> dict[str, str]:
        raise RuntimeError("vault unavailable")

    monkeypatch.setattr(function_app, "_aws_credentials", _fail)

    response = health(_request("deep=true"))

    assert response.status_code == 503
    body = json.loads(response.get_body().decode("utf-8"))
    assert body["status"] == "degraded"
    assert body["checks"] == {"keyVault": "error"}
