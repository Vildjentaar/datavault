"""Unit tests for the S3-triggered CSV profiling Lambda handler."""

from __future__ import annotations

import io
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

import handler
from profiler import MAX_FILE_BYTES

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"
BUCKET = "datavault-prod-data-123456789012"


class FakeClientError(Exception):
    """Minimal boto-style error exposing an ``Error.Code`` response."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.response = {"Error": {"Code": code}}


class FakeS3:
    def __init__(self, objects: dict[str, bytes]) -> None:
        self.objects = objects
        self.get_calls: list[str] = []

    def head_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        del Bucket
        if Key not in self.objects:
            raise FakeClientError("NoSuchKey")
        return {"ContentLength": len(self.objects[Key])}

    def get_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        del Bucket
        self.get_calls.append(Key)
        if Key not in self.objects:
            raise FakeClientError("NoSuchKey")
        return {"Body": io.BytesIO(self.objects[Key])}


class FakeTable:
    """Records update calls; optionally rejects them like a failed condition check."""

    def __init__(self, fail_condition: bool = False) -> None:
        self.calls: list[dict[str, Any]] = []
        self.fail_condition = fail_condition

    def update_item(self, **kwargs: Any) -> None:
        self.calls.append(kwargs)
        if self.fail_condition:
            raise FakeClientError("ConditionalCheckFailedException")


def s3_event(key: str) -> dict[str, Any]:
    return {
        "Records": [
            {
                "eventSource": "aws:s3",
                "eventName": "ObjectCreated:Put",
                "s3": {"bucket": {"name": BUCKET}, "object": {"key": key}},
            }
        ]
    }


def install_fakes(
    monkeypatch: pytest.MonkeyPatch,
    objects: dict[str, bytes],
    fail_condition: bool = False,
) -> tuple[FakeS3, FakeTable]:
    s3 = FakeS3(objects)
    table = FakeTable(fail_condition=fail_condition)
    monkeypatch.setattr(handler, "_S3_CLIENT", s3)
    monkeypatch.setattr(handler, "_DYNAMODB_TABLE", table)
    monkeypatch.setenv(handler.TABLE_NAME_ENV, "datavault-prod-datasets")
    return s3, table


def test_valid_csv_marks_record_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = (FIXTURES_DIR / "valid_demo.csv").read_bytes()
    _, table = install_fakes(monkeypatch, {"uploads/owner-1/dataset-1.csv": payload})

    result = handler.lambda_handler(s3_event("uploads/owner-1/dataset-1.csv"), None)

    assert result == {"processed": 1, "retryable_failures": 0}
    assert len(table.calls) == 1
    call = table.calls[0]
    assert call["Key"] == {"owner_id": "owner-1", "dataset_id": "dataset-1"}
    assert "attribute_exists(dataset_id)" in call["ConditionExpression"]
    assert call["ExpressionAttributeValues"][":status"] == "READY"
    profile = call["ExpressionAttributeValues"][":profile"]
    assert profile["row_count"] == 3
    assert profile["column_count"] == 3
    by_name = {column["name"]: column for column in profile["columns"]}
    assert by_name["age"]["missing_pct"] == Decimal("33.33")
    assert by_name["department"]["missing_pct"] == Decimal("0.0")
    assert call["ExpressionAttributeValues"][":size_bytes"] == len(payload)


def test_missing_values_are_profiled(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = (FIXTURES_DIR / "missing_values.csv").read_bytes()
    _, table = install_fakes(monkeypatch, {"uploads/owner-1/dataset-2.csv": payload})

    handler.lambda_handler(s3_event("uploads/owner-1/dataset-2.csv"), None)

    profile = table.calls[0]["ExpressionAttributeValues"][":profile"]
    by_name = {column["name"]: column for column in profile["columns"]}
    assert by_name["notes"]["missing_count"] == 2
    assert by_name["category"]["missing_count"] == 1
    assert by_name["id"]["missing_count"] == 0


def test_malformed_csv_marks_record_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = (FIXTURES_DIR / "malformed.csv").read_bytes()
    _, table = install_fakes(monkeypatch, {"uploads/owner-1/dataset-3.csv": payload})

    handler.lambda_handler(s3_event("uploads/owner-1/dataset-3.csv"), None)

    values = table.calls[0]["ExpressionAttributeValues"]
    assert values[":status"] == "FAILED"
    assert values[":error_message"]
    assert ":profile" not in values


def test_duplicate_event_does_not_overwrite_settled_record(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = (FIXTURES_DIR / "valid_demo.csv").read_bytes()
    _, table = install_fakes(
        monkeypatch,
        {"uploads/owner-1/dataset-1.csv": payload},
        fail_condition=True,
    )

    result = handler.lambda_handler(s3_event("uploads/owner-1/dataset-1.csv"), None)

    assert result == {"processed": 1, "retryable_failures": 0}
    assert len(table.calls) == 1
    assert table.calls[0]["ExpressionAttributeValues"][":pending"] == "PENDING"


def test_url_encoded_object_key_is_decoded(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = (FIXTURES_DIR / "valid_demo.csv").read_bytes()
    _, table = install_fakes(monkeypatch, {"uploads/owner 1/dataset 1.csv": payload})

    handler.lambda_handler(s3_event("uploads/owner+1/dataset%201.csv"), None)

    assert table.calls[0]["Key"] == {"owner_id": "owner 1", "dataset_id": "dataset 1"}


def test_oversized_object_marks_failed_without_download(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    oversized = b"a,b\n" + (b"1,2\n" * ((MAX_FILE_BYTES // 4) + 10))
    s3, table = install_fakes(monkeypatch, {"uploads/owner-1/dataset-4.csv": oversized})

    handler.lambda_handler(s3_event("uploads/owner-1/dataset-4.csv"), None)

    assert s3.get_calls == []
    values = table.calls[0]["ExpressionAttributeValues"]
    assert values[":status"] == "FAILED"
    assert "5 MiB" in values[":error_message"]


def test_unexpected_key_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    _, table = install_fakes(monkeypatch, {"other/owner-1/dataset-1.csv": b"a,b\n1,2\n"})

    handler.lambda_handler(s3_event("other/owner-1/dataset-1.csv"), None)

    assert table.calls == []


def test_transient_failure_requests_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    class FailingS3(FakeS3):
        def head_object(self, Bucket: str, Key: str) -> dict[str, Any]:
            del Bucket, Key
            raise FakeClientError("500")

    table = FakeTable()
    monkeypatch.setattr(handler, "_S3_CLIENT", FailingS3({}))
    monkeypatch.setattr(handler, "_DYNAMODB_TABLE", table)

    with pytest.raises(RuntimeError, match="failed transiently"):
        handler.lambda_handler(s3_event("uploads/owner-1/dataset-5.csv"), None)

    assert table.calls == []
