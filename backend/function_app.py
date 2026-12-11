"""Azure Functions v2 entrypoint for the DataVault REST API."""

from __future__ import annotations

import json

import azure.functions as func

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


@app.route(route="health", methods=["GET"])
def health(req: func.HttpRequest) -> func.HttpResponse:
    """Unauthenticated liveness check returning sanitized service metadata."""
    del req
    payload = {"status": "ok", "service": "datavault-api"}
    return func.HttpResponse(
        body=json.dumps(payload),
        status_code=200,
        mimetype="application/json",
    )
