"""Azure Functions v2 entrypoint for the DataVault REST API."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import azure.functions as func

from config import Settings
from errors import AppError, InvalidRequestError
from identity import resolve_identity
from serialization import dumps
from services import datasets
from services.aws import get_clients

LOGGER = logging.getLogger(__name__)

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 50


def get_settings() -> Settings:
    return Settings.from_env()


def _json(payload: Any, status_code: int = 200) -> func.HttpResponse:
    return func.HttpResponse(
        body=dumps(payload),
        status_code=status_code,
        mimetype="application/json",
    )


def _handle(action: Callable[[], func.HttpResponse]) -> func.HttpResponse:
    try:
        return action()
    except AppError as exc:
        return _json({"error": exc.code, "message": exc.message}, exc.status_code)
    except Exception:
        LOGGER.exception("Unhandled backend error")
        return _json(
            {"error": "internal_error", "message": "An unexpected error occurred."},
            500,
        )


def _dataset_id(req: func.HttpRequest) -> str:
    value = (req.route_params or {}).get("dataset_id", "").strip()
    if not value:
        raise InvalidRequestError("Dataset identifier is required.")
    return value


def _read_upload(req: func.HttpRequest) -> tuple[str, bytes]:
    files = getattr(req, "files", None)
    if not files:
        raise InvalidRequestError("A multipart form field named 'file' is required.")
    upload = files.get("file")
    if upload is None:
        raise InvalidRequestError("A multipart form field named 'file' is required.")
    return getattr(upload, "filename", "") or "", upload.read()


def _parse_limit(params: dict[str, str] | None) -> int:
    raw = (params or {}).get("limit")
    if raw is None or raw == "":
        return DEFAULT_PAGE_SIZE
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise InvalidRequestError("Limit must be an integer.") from exc
    if value < 1 or value > MAX_PAGE_SIZE:
        raise InvalidRequestError(f"Limit must be between 1 and {MAX_PAGE_SIZE}.")
    return value


@app.route(route="health", methods=["GET"])
def health(req: func.HttpRequest) -> func.HttpResponse:
    del req
    return _json({"status": "ok", "service": "datavault-api"})


@app.route(route="datasets", methods=["GET", "POST"])
def datasets_route(req: func.HttpRequest) -> func.HttpResponse:
    return _handle(lambda: _datasets(req))


def _datasets(req: func.HttpRequest) -> func.HttpResponse:
    identity = resolve_identity(req)
    settings = get_settings()

    if req.method == "POST":
        filename, content = _read_upload(req)
        table, s3 = get_clients(settings)
        result = datasets.upload_dataset(settings, identity, filename, content, table, s3)
        return _json(result, 202)

    table, _ = get_clients(settings)
    result = datasets.list_datasets(
        settings,
        identity,
        table,
        _parse_limit(req.params),
        (req.params or {}).get("next_token"),
    )
    return _json(result)


@app.route(route="datasets/{dataset_id}", methods=["GET", "DELETE"])
def dataset_detail_route(req: func.HttpRequest) -> func.HttpResponse:
    return _handle(lambda: _dataset_detail(req))


def _dataset_detail(req: func.HttpRequest) -> func.HttpResponse:
    identity = resolve_identity(req)
    settings = get_settings()
    dataset_id = _dataset_id(req)
    table, s3 = get_clients(settings)

    if req.method == "DELETE":
        datasets.delete_dataset(settings, identity, dataset_id, table, s3)
        return func.HttpResponse(status_code=204)

    return _json(datasets.get_dataset(settings, identity, dataset_id, table))


@app.route(route="datasets/{dataset_id}/download", methods=["GET"])
def dataset_download_route(req: func.HttpRequest) -> func.HttpResponse:
    return _handle(lambda: _dataset_download(req))


def _dataset_download(req: func.HttpRequest) -> func.HttpResponse:
    identity = resolve_identity(req)
    settings = get_settings()
    dataset_id = _dataset_id(req)
    table, s3 = get_clients(settings)
    return _json(datasets.create_download_url(settings, identity, dataset_id, table, s3))
