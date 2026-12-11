"""Dataset CRUD, upload, download, and deletion operations over DynamoDB and S3."""

from __future__ import annotations

import base64
import csv
import io
import json
import os
import re
import uuid
from datetime import UTC, datetime
from typing import Any

from botocore.exceptions import ClientError

from config import Settings
from errors import (
    InvalidRequestError,
    NotFoundError,
    PayloadTooLargeError,
    ServiceUnavailableError,
)
from identity import Identity
from services.aws import error_code, map_client_error

MISSING_OBJECT_CODES = frozenset({"NoSuchKey", "NotFound", "404"})
DOWNLOAD_URL_EXPIRES_SECONDS = 60
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 50

_SUMMARY_FIELDS = (
    "dataset_id",
    "filename",
    "size_bytes",
    "status",
    "created_at",
    "updated_at",
    "error_message",
)
_DETAIL_FIELDS = (*_SUMMARY_FIELDS, "profile")


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def sanitize_filename(filename: str) -> str:
    name = os.path.basename((filename or "").replace("\\", "/")).strip()
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    name = re.sub(r"_+", "_", name)
    name = re.sub(r"_+(\.[A-Za-z0-9]+)$", r"\1", name).strip("._")[:120]
    if not name:
        name = "dataset"
    if not name.lower().endswith(".csv"):
        name = f"{name}.csv"
    return name


def validate_upload(content: bytes, settings: Settings) -> None:
    """Lightweight API checks; full structural profiling remains the Lambda's job."""
    if not content:
        raise InvalidRequestError("CSV file is empty.")
    if len(content) > settings.max_file_bytes:
        raise PayloadTooLargeError("CSV file exceeds the 5 MiB limit.")

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidRequestError("CSV file must be UTF-8 or UTF-8-BOM.") from exc
    if not text.strip():
        raise InvalidRequestError("CSV file is empty.")

    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except (StopIteration, csv.Error) as exc:
        raise InvalidRequestError("CSV header row is missing or malformed.") from exc

    if not header or not any(cell.strip() for cell in header):
        raise InvalidRequestError("CSV header row is empty.")
    if len(header) > settings.max_columns:
        raise InvalidRequestError("CSV exceeds the 100-column limit.")

    rows = 0
    try:
        for _ in reader:
            rows += 1
            if rows > settings.max_data_rows:
                raise InvalidRequestError("CSV exceeds the 100,000-row limit.")
    except csv.Error as exc:
        raise InvalidRequestError("CSV is malformed.") from exc


def _summary(item: dict[str, Any]) -> dict[str, Any]:
    summary = {field: item[field] for field in _SUMMARY_FIELDS if field in item}
    profile = item.get("profile")
    if isinstance(profile, dict):
        summary["row_count"] = profile.get("row_count")
        summary["column_count"] = profile.get("column_count")
    return summary


def _detail(item: dict[str, Any]) -> dict[str, Any]:
    return {field: item[field] for field in _DETAIL_FIELDS if field in item}


def _encode_token(key: dict[str, Any]) -> str:
    payload = {"owner_id": key["owner_id"], "dataset_id": key["dataset_id"]}
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode_token(token: str) -> dict[str, str]:
    try:
        padded = token + "=" * (-len(token) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
    except Exception as exc:
        raise InvalidRequestError("Invalid pagination token.") from exc
    if (
        not isinstance(payload, dict)
        or set(payload) != {"owner_id", "dataset_id"}
        or not all(isinstance(value, str) and value for value in payload.values())
    ):
        raise InvalidRequestError("Invalid pagination token.")
    return payload


def _get_owned_item(table: Any, identity: Identity, dataset_id: str) -> dict[str, Any]:
    try:
        response = table.get_item(
            Key={"owner_id": identity.owner_id, "dataset_id": dataset_id},
            ConsistentRead=True,
        )
    except ClientError as exc:
        raise map_client_error(exc) from exc
    item = response.get("Item")
    if not item:
        raise NotFoundError()
    return item


def _item_exists(table: Any, identity: Identity, dataset_id: str) -> bool:
    try:
        response = table.get_item(
            Key={"owner_id": identity.owner_id, "dataset_id": dataset_id},
            ConsistentRead=True,
        )
    except ClientError as exc:
        raise map_client_error(exc) from exc
    return bool(response.get("Item"))


def _mark_upload_failed(table: Any, identity: Identity, dataset_id: str) -> None:
    """Record failure only while the item is still PENDING; never overwrite Lambda results."""
    try:
        table.update_item(
            Key={"owner_id": identity.owner_id, "dataset_id": dataset_id},
            UpdateExpression=(
                "SET #status = :failed, updated_at = :updated_at, error_message = :error"
            ),
            ConditionExpression="#status = :pending AND attribute_exists(dataset_id)",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":failed": "FAILED",
                ":pending": "PENDING",
                ":updated_at": _now(),
                ":error": "Upload to object storage failed.",
            },
        )
    except ClientError:
        pass


def upload_dataset(
    settings: Settings,
    identity: Identity,
    filename: str,
    content: bytes,
    table: Any,
    s3: Any,
) -> dict[str, Any]:
    if not filename.lower().endswith(".csv"):
        raise InvalidRequestError("Only CSV uploads are supported.")
    validate_upload(content, settings)

    dataset_id = str(uuid.uuid4())
    object_key = f"uploads/{identity.owner_id}/{dataset_id}.csv"
    now = _now()
    item = {
        "owner_id": identity.owner_id,
        "dataset_id": dataset_id,
        "filename": sanitize_filename(filename),
        "size_bytes": len(content),
        "status": "PENDING",
        "created_at": now,
        "updated_at": now,
        "object_key": object_key,
    }

    try:
        table.put_item(Item=item, ConditionExpression="attribute_not_exists(dataset_id)")
    except ClientError as exc:
        raise map_client_error(exc) from exc

    try:
        s3.put_object(
            Bucket=settings.s3_bucket,
            Key=object_key,
            Body=content,
            ContentType="text/csv",
        )
    except Exception as exc:
        _mark_upload_failed(table, identity, dataset_id)
        if isinstance(exc, ClientError):
            raise map_client_error(exc) from exc
        raise ServiceUnavailableError() from exc

    return {"dataset_id": dataset_id, "status": "PENDING"}


def list_datasets(
    settings: Settings,
    identity: Identity,
    table: Any,
    limit: int = DEFAULT_PAGE_SIZE,
    next_token: str | None = None,
) -> dict[str, Any]:
    del settings
    bounded_limit = max(1, min(limit, MAX_PAGE_SIZE))
    request: dict[str, Any] = {
        "KeyConditionExpression": "owner_id = :owner",
        "ExpressionAttributeValues": {":owner": identity.owner_id},
        "Limit": bounded_limit,
    }
    if next_token:
        request["ExclusiveStartKey"] = _decode_token(next_token)

    try:
        response = table.query(**request)
    except ClientError as exc:
        raise map_client_error(exc) from exc

    last_key = response.get("LastEvaluatedKey")
    return {
        "items": [_summary(item) for item in response.get("Items", [])],
        "next_token": _encode_token(last_key) if last_key else None,
    }


def get_dataset(
    settings: Settings,
    identity: Identity,
    dataset_id: str,
    table: Any,
) -> dict[str, Any]:
    del settings
    return _detail(_get_owned_item(table, identity, dataset_id))


def create_download_url(
    settings: Settings,
    identity: Identity,
    dataset_id: str,
    table: Any,
    s3: Any,
) -> dict[str, Any]:
    item = _get_owned_item(table, identity, dataset_id)
    object_key = item.get("object_key") or f"uploads/{identity.owner_id}/{dataset_id}.csv"

    try:
        s3.head_object(Bucket=settings.s3_bucket, Key=object_key)
    except ClientError as exc:
        if error_code(exc) in MISSING_OBJECT_CODES:
            raise NotFoundError("Dataset object is not available.") from exc
        raise map_client_error(exc) from exc

    url = s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.s3_bucket, "Key": object_key},
        ExpiresIn=DOWNLOAD_URL_EXPIRES_SECONDS,
    )
    return {
        "dataset_id": dataset_id,
        "download_url": url,
        "expires_in": DOWNLOAD_URL_EXPIRES_SECONDS,
    }


def delete_dataset(
    settings: Settings,
    identity: Identity,
    dataset_id: str,
    table: Any,
    s3: Any,
) -> None:
    item = _get_owned_item(table, identity, dataset_id)
    object_key = item.get("object_key") or f"uploads/{identity.owner_id}/{dataset_id}.csv"

    if item.get("status") != "DELETING":
        try:
            table.update_item(
                Key={"owner_id": identity.owner_id, "dataset_id": dataset_id},
                UpdateExpression="SET #status = :deleting, updated_at = :updated_at",
                ConditionExpression="attribute_exists(dataset_id) AND #status <> :deleting",
                ExpressionAttributeNames={"#status": "status"},
                ExpressionAttributeValues={
                    ":deleting": "DELETING",
                    ":updated_at": _now(),
                },
            )
        except ClientError as exc:
            if error_code(exc) != "ConditionalCheckFailedException":
                raise map_client_error(exc) from exc
            if not _item_exists(table, identity, dataset_id):
                return

    try:
        s3.delete_object(Bucket=settings.s3_bucket, Key=object_key)
    except ClientError as exc:
        raise map_client_error(exc) from exc

    try:
        table.delete_item(
            Key={"owner_id": identity.owner_id, "dataset_id": dataset_id},
            ConditionExpression="#status = :deleting",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":deleting": "DELETING"},
        )
    except ClientError as exc:
        if error_code(exc) == "ConditionalCheckFailedException":
            if not _item_exists(table, identity, dataset_id):
                return
            raise ServiceUnavailableError() from exc
        raise map_client_error(exc) from exc
