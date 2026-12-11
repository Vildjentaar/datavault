"""S3 ObjectCreated handler: profile an uploaded CSV and transition PENDING to READY/FAILED."""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from urllib.parse import unquote_plus

from profiler import MAX_FILE_BYTES, CsvValidationError, profile_csv_bytes

LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.INFO)

TABLE_NAME_ENV = "DATAVAULT_TABLE_NAME"
MAX_ERROR_MESSAGE_LENGTH = 200
UPLOADS_PREFIX = "uploads/"

_S3_CLIENT: Any = None
_DYNAMODB_TABLE: Any = None


def _get_s3_client() -> Any:
    """Lazily create the S3 client so unit tests can inject a fake without boto3."""
    global _S3_CLIENT
    if _S3_CLIENT is None:
        import boto3

        _S3_CLIENT = boto3.client("s3")
    return _S3_CLIENT


def _get_dynamodb_table() -> Any:
    """Lazily create the DynamoDB table resource so unit tests can inject a fake."""
    global _DYNAMODB_TABLE
    if _DYNAMODB_TABLE is None:
        import boto3

        table_name = os.environ.get(TABLE_NAME_ENV, "").strip()
        if not table_name:
            raise RuntimeError(f"Missing required environment variable {TABLE_NAME_ENV}.")
        _DYNAMODB_TABLE = boto3.resource("dynamodb").Table(table_name)
    return _DYNAMODB_TABLE


def _now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _error_code(exc: Exception) -> str:
    """Extract a boto-style error code without importing botocore at module scope."""
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        error = response.get("Error", {})
        if isinstance(error, dict):
            code = error.get("Code")
            if isinstance(code, str):
                return code
        metadata = response.get("ResponseMetadata", {})
        if isinstance(metadata, dict) and metadata.get("HTTPStatusCode") is not None:
            return str(metadata["HTTPStatusCode"])
    return ""


def _sanitize_error(message: str) -> str:
    """Collapse whitespace and bound error text; never include CSV contents or stack traces."""
    cleaned = " ".join(message.split())
    return cleaned[:MAX_ERROR_MESSAGE_LENGTH]


def _to_dynamodb_compatible(value: Any) -> Any:
    """Convert floats to Decimal because the boto3 DynamoDB resource rejects float."""
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {key: _to_dynamodb_compatible(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_dynamodb_compatible(item) for item in value]
    return value


def _parse_object_key(key: str) -> tuple[str, str]:
    parts = key.split("/")
    if len(parts) != 3 or parts[0] != UPLOADS_PREFIX.rstrip("/") or not parts[1] or not parts[2]:
        raise CsvValidationError("Object key does not match uploads/{owner_id}/{dataset_id}.csv.")
    filename = parts[2]
    if not filename.endswith(".csv") or len(filename) == len(".csv"):
        raise CsvValidationError("Object key does not match uploads/{owner_id}/{dataset_id}.csv.")
    return parts[1], filename[: -len(".csv")]


def _update_status(
    table: Any,
    owner_id: str,
    dataset_id: str,
    status: str,
    profile: dict[str, Any] | None = None,
    error_message: str | None = None,
) -> None:
    """Conditionally move an existing PENDING item; never recreate deleted or settled items."""
    set_parts = ["#status = :status", "updated_at = :updated_at"]
    names = {"#status": "status"}
    values: dict[str, Any] = {
        ":status": status,
        ":updated_at": _now_iso(),
        ":pending": "PENDING",
    }

    if profile is not None:
        set_parts.append("#profile = :profile")
        set_parts.append("size_bytes = :size_bytes")
        names["#profile"] = "profile"
        values[":profile"] = _to_dynamodb_compatible(profile)
        values[":size_bytes"] = profile["size_bytes"]

    if error_message is not None:
        set_parts.append("error_message = :error_message")
        values[":error_message"] = error_message

    try:
        table.update_item(
            Key={"owner_id": owner_id, "dataset_id": dataset_id},
            UpdateExpression="SET " + ", ".join(set_parts),
            ConditionExpression="attribute_exists(dataset_id) AND #status = :pending",
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
        )
    except Exception as exc:
        if _error_code(exc) == "ConditionalCheckFailedException":
            LOGGER.info(
                "Dataset %s is no longer PENDING; skipping duplicate or stale event.",
                dataset_id,
            )
            return
        raise


def _process_record(record: dict[str, Any], s3: Any, table: Any) -> None:
    s3_info = record.get("s3", {})
    bucket = s3_info.get("bucket", {}).get("name")
    raw_key = s3_info.get("object", {}).get("key")
    if not bucket or not raw_key:
        LOGGER.warning("Skipping S3 record without bucket name or object key.")
        return

    key = unquote_plus(raw_key)
    try:
        owner_id, dataset_id = _parse_object_key(key)
    except CsvValidationError as exc:
        LOGGER.warning("Skipping unexpected S3 object key: %s", exc)
        return

    try:
        head = s3.head_object(Bucket=bucket, Key=key)
    except Exception as exc:
        if _error_code(exc) in {"404", "NoSuchKey", "NotFound"}:
            LOGGER.warning("Uploaded object for dataset %s is unavailable.", dataset_id)
            _update_status(
                table,
                owner_id,
                dataset_id,
                "FAILED",
                error_message="Uploaded object could not be read.",
            )
            return
        raise

    content_length = int(head.get("ContentLength", 0))
    if content_length > MAX_FILE_BYTES:
        LOGGER.info("Dataset %s exceeds the 5 MiB file limit.", dataset_id)
        _update_status(
            table,
            owner_id,
            dataset_id,
            "FAILED",
            error_message="CSV file exceeds the 5 MiB maximum size limit.",
        )
        return

    try:
        body = s3.get_object(Bucket=bucket, Key=key)["Body"].read(MAX_FILE_BYTES + 1)
    except Exception as exc:
        if _error_code(exc) in {"404", "NoSuchKey", "NotFound"}:
            LOGGER.warning("Uploaded object for dataset %s disappeared.", dataset_id)
            _update_status(
                table,
                owner_id,
                dataset_id,
                "FAILED",
                error_message="Uploaded object could not be read.",
            )
            return
        raise

    try:
        profile = profile_csv_bytes(body)
    except CsvValidationError as exc:
        LOGGER.info("Dataset %s failed CSV validation: %s", dataset_id, exc)
        _update_status(
            table,
            owner_id,
            dataset_id,
            "FAILED",
            error_message=_sanitize_error(str(exc)),
        )
        return

    _update_status(table, owner_id, dataset_id, "READY", profile=profile.to_dict())
    LOGGER.info("Dataset %s profiled and marked READY.", dataset_id)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, int]:
    """Process every S3 record and request a retry only for transient failures."""
    del context
    records = event.get("Records", []) if isinstance(event, dict) else []
    if not records:
        LOGGER.warning("Received S3 event with no records.")
        return {"processed": 0, "retryable_failures": 0}

    s3 = _get_s3_client()
    table = _get_dynamodb_table()

    retryable_failures = 0
    for record in records:
        try:
            _process_record(record, s3, table)
        except Exception:
            retryable_failures += 1
            LOGGER.exception("Transient error processing an S3 record; requesting retry.")

    if retryable_failures:
        raise RuntimeError(
            f"{retryable_failures} of {len(records)} S3 record(s) failed transiently."
        )

    return {"processed": len(records), "retryable_failures": 0}
