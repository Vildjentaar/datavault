"""AWS client construction reusing the Phase 05 Key Vault credential path."""

from __future__ import annotations

import json
import os
import time
from typing import Any

from config import Settings
from errors import AppError, NotFoundError, ServiceUnavailableError

CREDENTIAL_CACHE_SECONDS = 300
_credential_cache: tuple[float, dict[str, str]] | None = None


def error_code(exc: Exception) -> str:
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        error = response.get("Error", {})
        if isinstance(error, dict) and isinstance(error.get("Code"), str):
            return error["Code"]
        metadata = response.get("ResponseMetadata", {})
        if isinstance(metadata, dict) and metadata.get("HTTPStatusCode") is not None:
            return str(metadata["HTTPStatusCode"])
    return ""


def map_client_error(exc: Exception, *, missing_codes: frozenset[str] = frozenset()) -> AppError:
    """Return a sanitized application error; never expose the AWS error text."""
    if error_code(exc) in missing_codes:
        return NotFoundError()
    return ServiceUnavailableError()


def get_aws_credentials(settings: Settings, credential: Any | None = None) -> dict[str, str]:
    """Fetch the restricted AWS key pair from Key Vault; cache only managed-identity reads."""
    global _credential_cache

    now = time.monotonic()
    if credential is None and _credential_cache is not None:
        if now - _credential_cache[0] < CREDENTIAL_CACHE_SECONDS:
            return _credential_cache[1]

    from azure.identity import ManagedIdentityCredential
    from azure.keyvault.secrets import SecretClient

    try:
        azure_credential = credential
        if azure_credential is None:
            client_id = os.environ.get("AZURE_CLIENT_ID") or None
            azure_credential = ManagedIdentityCredential(client_id=client_id)
        secret_client = SecretClient(vault_url=settings.key_vault_uri, credential=azure_credential)
        payload = json.loads(secret_client.get_secret(settings.secret_name).value or "{}")
        credentials = {
            "aws_access_key_id": payload["AccessKeyId"],
            "aws_secret_access_key": payload["SecretAccessKey"],
        }
    except Exception as exc:
        raise ServiceUnavailableError() from exc

    if credential is None:
        _credential_cache = (now, credentials)
    return credentials


def get_clients(settings: Settings, credential: Any | None = None) -> tuple[Any, Any]:
    """Return the DynamoDB table resource and S3 client for the configured account."""
    import boto3

    credentials = get_aws_credentials(settings, credential)
    dynamodb = boto3.resource("dynamodb", region_name=settings.aws_region, **credentials)
    s3 = boto3.client(
        "s3",
        region_name=settings.aws_region,
        endpoint_url=f"https://s3.{settings.aws_region}.amazonaws.com",
        **credentials,
    )
    return dynamodb.Table(settings.table_name), s3
