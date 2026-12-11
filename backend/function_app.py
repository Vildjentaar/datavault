"""Azure Functions v2 entrypoint for the DataVault REST API."""

from __future__ import annotations

import json
import os
import time
from typing import Any

import azure.functions as func

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

KEY_VAULT_URI_ENV = "KEY_VAULT_URI"
AWS_CREDENTIAL_NAME_ENV = "AWS_RUNTIME_SECRET_NAME"
AWS_REGION_ENV = "AWS_REGION"
TABLE_NAME_ENV = "DATAVAULT_TABLE_NAME"
DEFAULT_AWS_CREDENTIAL_NAME = "aws-runtime-credentials"
HEALTH_OWNER_ID = "healthcheck"
CREDENTIAL_CACHE_SECONDS = 300

_credential_cache: tuple[float, dict[str, str]] | None = None


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable {name}.")
    return value


def _aws_credentials() -> dict[str, str]:
    """Fetch the restricted AWS key pair from Key Vault via managed identity, cached briefly."""
    global _credential_cache

    now = time.monotonic()
    if _credential_cache is not None and now - _credential_cache[0] < CREDENTIAL_CACHE_SECONDS:
        return _credential_cache[1]

    from azure.identity import ManagedIdentityCredential
    from azure.keyvault.secrets import SecretClient

    client_id = os.environ.get("AZURE_CLIENT_ID") or None
    credential = ManagedIdentityCredential(client_id=client_id)
    client = SecretClient(vault_url=_required_env(KEY_VAULT_URI_ENV), credential=credential)
    secret_name = os.environ.get(AWS_CREDENTIAL_NAME_ENV, DEFAULT_AWS_CREDENTIAL_NAME)
    payload: Any = json.loads(client.get_secret(secret_name).value or "{}")

    credentials = {
        "aws_access_key_id": payload["AccessKeyId"],
        "aws_secret_access_key": payload["SecretAccessKey"],
    }
    _credential_cache = (now, credentials)
    return credentials


def _query_health_record(credentials: dict[str, str]) -> None:
    """Run a permitted, non-destructive owner-scoped query against the dataset table."""
    import boto3

    client = boto3.client(
        "dynamodb",
        region_name=os.environ.get(AWS_REGION_ENV, "eu-north-1"),
        **credentials,
    )
    client.query(
        TableName=_required_env(TABLE_NAME_ENV),
        KeyConditionExpression="owner_id = :owner",
        ExpressionAttributeValues={":owner": {"S": HEALTH_OWNER_ID}},
        Limit=1,
    )


@app.route(route="health", methods=["GET"])
def health(req: func.HttpRequest) -> func.HttpResponse:
    """Liveness check; `?deep=1` also verifies Key Vault and AWS access without exposing values."""
    deep = (req.params.get("deep") or "").strip().lower() in {"1", "true", "yes"}
    payload: dict[str, Any] = {"status": "ok", "service": "datavault-api"}
    status_code = 200

    if deep:
        checks: dict[str, str] = {}
        credentials: dict[str, str] | None = None
        try:
            credentials = _aws_credentials()
            checks["keyVault"] = "ok"
        except Exception:
            checks["keyVault"] = "error"

        if credentials is not None:
            try:
                _query_health_record(credentials)
                checks["aws"] = "ok"
            except Exception:
                checks["aws"] = "error"

        payload["checks"] = checks
        if any(value != "ok" for value in checks.values()):
            payload["status"] = "degraded"
            status_code = 503

    return func.HttpResponse(
        body=json.dumps(payload),
        status_code=status_code,
        mimetype="application/json",
    )
