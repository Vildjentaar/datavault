"""HTTP and service tests for the Phase 06 dataset API."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest
from botocore.exceptions import ClientError

import function_app
from config import Settings
from errors import ForbiddenError
from identity import Identity
from services import datasets


class FakeClientError(ClientError):
    def __init__(self, code: str) -> None:
        super().__init__({"Error": {"Code": code, "Message": code}}, "TestOperation")


class FakeUpload:
    def __init__(self, filename: str, content: bytes) -> None:
        self.filename = filename
        self.content = content

    def read(self) -> bytes:
        return self.content


class FakeRequest:
    def __init__(
        self,
        method: str = "GET",
        params: dict[str, str] | None = None,
        route_params: dict[str, str] | None = None,
        files: dict[str, FakeUpload] | None = None,
    ) -> None:
        self.method = method
        self.params = params or {}
        self.route_params = route_params or {}
        if files is not None:
            self.files = files


class FakeTable:
    def __init__(
        self,
        items: list[dict[str, Any]] | None = None,
        events: list[tuple[str, Any]] | None = None,
    ) -> None:
        self.items = {(item["owner_id"], item["dataset_id"]): dict(item) for item in items or []}
        self.calls: list[tuple[str, Any]] = []
        self.events = events if events is not None else []
        self.fail_put = False
        self.fail_get = False
        self.fail_query = False
        self.fail_update = False
        self.fail_delete = False

    def put_item(self, Item: dict[str, Any], ConditionExpression: str | None = None) -> None:  # noqa: N803
        key = (Item["owner_id"], Item["dataset_id"])
        self.calls.append(("put_item", Item))
        self.events.append(("ddb_put", key))
        if self.fail_put:
            raise FakeClientError("500")
        if (
            ConditionExpression
            and "attribute_not_exists" in ConditionExpression
            and key in self.items
        ):
            raise FakeClientError("ConditionalCheckFailedException")
        self.items[key] = dict(Item)

    def get_item(self, Key: dict[str, str], ConsistentRead: bool = False) -> dict[str, Any]:  # noqa: N803
        del ConsistentRead
        self.calls.append(("get_item", Key))
        if self.fail_get:
            raise FakeClientError("500")
        item = self.items.get((Key["owner_id"], Key["dataset_id"]))
        return {"Item": dict(item)} if item else {}

    def query(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("query", kwargs))
        if self.fail_query:
            raise FakeClientError("ThrottlingException")
        owner = kwargs["ExpressionAttributeValues"][":owner"]
        items = sorted(
            (item for (item_owner, _), item in self.items.items() if item_owner == owner),
            key=lambda item: item["dataset_id"],
        )
        start = kwargs.get("ExclusiveStartKey")
        if start:
            items = [item for item in items if item["dataset_id"] > start["dataset_id"]]
        limit = kwargs.get("Limit", len(items))
        page = items[:limit]
        response: dict[str, Any] = {"Items": [dict(item) for item in page]}
        if len(items) > limit:
            response["LastEvaluatedKey"] = {
                "owner_id": owner,
                "dataset_id": page[-1]["dataset_id"],
            }
        return response

    def update_item(self, **kwargs: Any) -> None:
        self.calls.append(("update_item", kwargs))
        self.events.append(("ddb_update", kwargs["Key"]))
        if self.fail_update:
            raise FakeClientError("500")
        key = (kwargs["Key"]["owner_id"], kwargs["Key"]["dataset_id"])
        item = self.items.get(key)
        condition = kwargs.get("ConditionExpression", "")
        values = kwargs.get("ExpressionAttributeValues", {})

        if "attribute_exists" in condition and item is None:
            raise FakeClientError("ConditionalCheckFailedException")
        if ":pending" in values and item is not None and item.get("status") != values[":pending"]:
            raise FakeClientError("ConditionalCheckFailedException")
        if (
            ":deleting" in values
            and "<>" in condition
            and item is not None
            and item.get("status") == values[":deleting"]
        ):
            raise FakeClientError("ConditionalCheckFailedException")

        if item is None:
            return
        for key_name in (":status", ":failed", ":deleting"):
            if key_name in values:
                item["status"] = values[key_name]
        if ":updated_at" in values:
            item["updated_at"] = values[":updated_at"]
        if ":profile" in values:
            item["profile"] = values[":profile"]
        if ":error" in values:
            item["error_message"] = values[":error"]

    def delete_item(
        self,
        Key: dict[str, str],  # noqa: N803
        ConditionExpression: str | None = None,  # noqa: N803
        ExpressionAttributeNames: dict[str, str] | None = None,  # noqa: N803
        ExpressionAttributeValues: dict[str, Any] | None = None,  # noqa: N803
    ) -> None:
        del ExpressionAttributeNames
        self.calls.append(("delete_item", Key))
        if self.fail_delete:
            raise FakeClientError("500")
        key = (Key["owner_id"], Key["dataset_id"])
        item = self.items.get(key)
        if ConditionExpression and ExpressionAttributeValues:
            expected = ExpressionAttributeValues.get(":deleting")
            if expected is not None and (item is None or item.get("status") != expected):
                raise FakeClientError("ConditionalCheckFailedException")
        self.items.pop(key, None)


class FakeS3:
    def __init__(
        self,
        objects: dict[str, bytes] | None = None,
        events: list[tuple[str, Any]] | None = None,
    ) -> None:
        self.objects = dict(objects or {})
        self.events = events if events is not None else []
        self.presign_calls: list[tuple[str, dict[str, Any], int]] = []
        self.fail_put = False
        self.fail_head = False
        self.fail_delete = False

    def put_object(
        self,
        Bucket: str,  # noqa: N803
        Key: str,  # noqa: N803
        Body: bytes,  # noqa: N803
        ContentType: str | None = None,  # noqa: N803
    ) -> None:
        del Bucket, ContentType
        self.events.append(("s3_put", Key))
        if self.fail_put:
            raise FakeClientError("500")
        self.objects[Key] = Body

    def head_object(self, Bucket: str, Key: str) -> dict[str, int]:  # noqa: N803
        del Bucket
        if self.fail_head:
            raise FakeClientError("500")
        if Key not in self.objects:
            raise FakeClientError("404")
        return {"ContentLength": len(self.objects[Key])}

    def delete_object(self, Bucket: str, Key: str) -> None:  # noqa: N803
        del Bucket
        if self.fail_delete:
            raise FakeClientError("500")
        self.objects.pop(Key, None)

    def generate_presigned_url(
        self,
        operation: str,
        Params: dict[str, Any],  # noqa: N803
        ExpiresIn: int,  # noqa: N803
    ) -> str:
        self.presign_calls.append((operation, Params, ExpiresIn))
        return f"https://example.invalid/{Params['Key']}?expires={ExpiresIn}"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        key_vault_uri="https://vault.example/",
        aws_region="eu-north-1",
        s3_bucket="datavault-test-bucket",
        table_name="datavault-test-table",
    )


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> tuple[FakeTable, FakeS3]:
    events: list[tuple[str, Any]] = []
    table = FakeTable(events=events)
    s3 = FakeS3(events=events)
    monkeypatch.setattr(function_app, "resolve_identity", lambda req: Identity("owner-a"))
    monkeypatch.setattr(function_app, "get_settings", lambda: settings)
    monkeypatch.setattr(
        function_app,
        "get_clients",
        lambda settings_arg, credential=None: (table, s3),
    )
    return table, s3


def _body(response: Any) -> dict[str, Any]:
    return json.loads(response.get_body().decode("utf-8"))


def _upload_request(filename: str, content: bytes) -> FakeRequest:
    return FakeRequest(method="POST", files={"file": FakeUpload(filename, content)})


def test_dataset_routes_require_identity() -> None:
    response = function_app.datasets_route(FakeRequest(method="GET"))

    assert response.status_code == 401
    assert _body(response)["error"] == "unauthenticated"


def test_dataset_routes_return_403_for_missing_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    def _forbidden(req: Any) -> Identity:
        del req
        raise ForbiddenError()

    monkeypatch.setattr(function_app, "resolve_identity", _forbidden)
    response = function_app.datasets_route(FakeRequest(method="GET"))

    assert response.status_code == 403
    assert _body(response)["error"] == "forbidden"


def test_upload_creates_pending_record_before_s3_object(
    api: tuple[FakeTable, FakeS3],
) -> None:
    table, s3 = api
    content = b"age,department,gpa\n20,CS,3.2\n"

    response = function_app.datasets_route(_upload_request("my data!.csv", content))

    assert response.status_code == 202
    body = _body(response)
    assert body["status"] == "PENDING"
    UUID(body["dataset_id"])
    assert len(table.items) == 1
    item = next(iter(table.items.values()))
    assert item["status"] == "PENDING"
    assert item["filename"] == "my_data.csv"
    assert item["object_key"] == f"uploads/owner-a/{body['dataset_id']}.csv"
    assert s3.objects[item["object_key"]] == content
    assert table.events == [
        ("ddb_put", ("owner-a", body["dataset_id"])),
        ("s3_put", item["object_key"]),
    ]


def test_upload_rejects_missing_file(api: tuple[FakeTable, FakeS3]) -> None:
    table, s3 = api
    response = function_app.datasets_route(FakeRequest(method="POST", files={}))

    assert response.status_code == 400
    assert table.calls == []
    assert s3.events == []


def test_upload_rejects_non_csv(api: tuple[FakeTable, FakeS3]) -> None:
    response = function_app.datasets_route(_upload_request("notes.txt", b"a,b\n1,2\n"))

    assert response.status_code == 400


def test_upload_rejects_oversized_file(api: tuple[FakeTable, FakeS3]) -> None:
    table, s3 = api
    oversized = b"a,b\n" + (b"1,2\n" * (5 * 1024 * 1024 // 4))

    response = function_app.datasets_route(_upload_request("big.csv", oversized))

    assert response.status_code == 413
    assert table.items == {}
    assert s3.objects == {}


def test_upload_rejects_too_many_columns(api: tuple[FakeTable, FakeS3]) -> None:
    header = ",".join(f"c{i}" for i in range(101))
    response = function_app.datasets_route(_upload_request("wide.csv", f"{header}\n".encode()))

    assert response.status_code == 400


def test_upload_rejects_too_many_rows(api: tuple[FakeTable, FakeS3]) -> None:
    content = b"a,b\n" + (b"1,2\n" * 100_001)

    response = function_app.datasets_route(_upload_request("long.csv", content))

    assert response.status_code == 400


def test_upload_failure_marks_record_failed(
    api: tuple[FakeTable, FakeS3],
) -> None:
    table, s3 = api
    s3.fail_put = True

    response = function_app.datasets_route(_upload_request("valid.csv", b"a,b\n1,2\n"))

    assert response.status_code == 503
    assert table.items
    item = next(iter(table.items.values()))
    assert item["status"] == "FAILED"
    assert "Upload" in item["error_message"]


def test_upload_failure_does_not_overwrite_ready(settings: Settings) -> None:
    table = FakeTable(items=[{"owner_id": "owner-a", "dataset_id": "d1", "status": "READY"}])

    datasets._mark_upload_failed(table, Identity("owner-a"), "d1")

    assert table.items[("owner-a", "d1")]["status"] == "READY"


def test_detail_returns_metadata_and_enforces_owner_isolation(
    api: tuple[FakeTable, FakeS3],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    table, _ = api
    table.items[("owner-a", "d1")] = {
        "owner_id": "owner-a",
        "dataset_id": "d1",
        "filename": "valid.csv",
        "size_bytes": 10,
        "status": "READY",
        "profile": {"row_count": Decimal("3")},
    }

    response = function_app.dataset_detail_route(FakeRequest(route_params={"dataset_id": "d1"}))
    assert response.status_code == 200
    assert _body(response)["filename"] == "valid.csv"

    monkeypatch.setattr(function_app, "resolve_identity", lambda req: Identity("owner-b"))
    response = function_app.dataset_detail_route(FakeRequest(route_params={"dataset_id": "d1"}))
    assert response.status_code == 404


def test_list_queries_owner_with_pagination(api: tuple[FakeTable, FakeS3]) -> None:
    table, _ = api
    for dataset_id in ("a1", "a2", "a3"):
        table.items[("owner-a", dataset_id)] = {
            "owner_id": "owner-a",
            "dataset_id": dataset_id,
            "filename": f"{dataset_id}.csv",
            "status": "READY",
        }
    table.items[("owner-b", "b1")] = {
        "owner_id": "owner-b",
        "dataset_id": "b1",
        "filename": "b1.csv",
        "status": "READY",
    }

    first = function_app.datasets_route(FakeRequest(method="GET", params={"limit": "2"}))
    first_body = _body(first)
    assert first.status_code == 200
    assert len(first_body["items"]) == 2
    assert all(item["dataset_id"].startswith("a") for item in first_body["items"])
    assert first_body["next_token"]

    second = function_app.datasets_route(
        FakeRequest(method="GET", params={"limit": "2", "next_token": first_body["next_token"]})
    )
    second_body = _body(second)
    assert [item["dataset_id"] for item in second_body["items"]] == ["a3"]
    assert second_body["next_token"] is None

    query_call = next(call for call in table.calls if call[0] == "query")[1]
    assert query_call["KeyConditionExpression"] == "owner_id = :owner"


def test_download_returns_short_lived_presigned_url(api: tuple[FakeTable, FakeS3]) -> None:
    table, s3 = api
    table.items[("owner-a", "d1")] = {
        "owner_id": "owner-a",
        "dataset_id": "d1",
        "object_key": "uploads/owner-a/d1.csv",
        "status": "READY",
    }
    s3.objects["uploads/owner-a/d1.csv"] = b"a,b\n1,2\n"

    response = function_app.dataset_download_route(FakeRequest(route_params={"dataset_id": "d1"}))

    assert response.status_code == 200
    body = _body(response)
    assert body["expires_in"] == 60
    assert s3.presign_calls[0][2] == 60


def test_download_missing_object_returns_404(api: tuple[FakeTable, FakeS3]) -> None:
    table, _ = api
    table.items[("owner-a", "d1")] = {
        "owner_id": "owner-a",
        "dataset_id": "d1",
        "object_key": "uploads/owner-a/d1.csv",
        "status": "READY",
    }

    response = function_app.dataset_detail_route(FakeRequest(route_params={"dataset_id": "d1"}))
    assert response.status_code == 200

    response = function_app.dataset_download_route(FakeRequest(route_params={"dataset_id": "d1"}))
    assert response.status_code == 404


def test_delete_removes_object_and_record_then_returns_404(
    api: tuple[FakeTable, FakeS3],
) -> None:
    table, s3 = api
    table.items[("owner-a", "d1")] = {
        "owner_id": "owner-a",
        "dataset_id": "d1",
        "object_key": "uploads/owner-a/d1.csv",
        "status": "READY",
    }
    s3.objects["uploads/owner-a/d1.csv"] = b"a,b\n1,2\n"

    response = function_app.dataset_detail_route(
        FakeRequest(method="DELETE", route_params={"dataset_id": "d1"})
    )

    assert response.status_code == 204
    assert table.items == {}
    assert s3.objects == {}

    response = function_app.dataset_detail_route(
        FakeRequest(method="DELETE", route_params={"dataset_id": "d1"})
    )
    assert response.status_code == 404


def test_delete_partial_failure_leaves_deleting_and_retry_succeeds(
    api: tuple[FakeTable, FakeS3],
) -> None:
    table, s3 = api
    table.items[("owner-a", "d1")] = {
        "owner_id": "owner-a",
        "dataset_id": "d1",
        "object_key": "uploads/owner-a/d1.csv",
        "status": "READY",
    }
    s3.objects["uploads/owner-a/d1.csv"] = b"a,b\n1,2\n"
    s3.fail_delete = True

    response = function_app.dataset_detail_route(
        FakeRequest(method="DELETE", route_params={"dataset_id": "d1"})
    )
    assert response.status_code == 503
    assert table.items[("owner-a", "d1")]["status"] == "DELETING"

    s3.fail_delete = False
    response = function_app.dataset_detail_route(
        FakeRequest(method="DELETE", route_params={"dataset_id": "d1"})
    )
    assert response.status_code == 204
    assert table.items == {}
    assert s3.objects == {}


def test_dynamodb_decimal_values_serialize_as_numbers(
    api: tuple[FakeTable, FakeS3],
) -> None:
    table, _ = api
    table.items[("owner-a", "d1")] = {
        "owner_id": "owner-a",
        "dataset_id": "d1",
        "status": "READY",
        "profile": {
            "row_count": Decimal("3"),
            "column_count": Decimal("3"),
            "columns": [{"name": "age", "missing_pct": Decimal("33.33")}],
        },
    }

    response = function_app.dataset_detail_route(FakeRequest(route_params={"dataset_id": "d1"}))
    body = json.loads(response.get_body().decode("utf-8"))

    assert body["profile"]["row_count"] == 3
    assert body["profile"]["columns"][0]["missing_pct"] == 33.33


def test_aws_query_failure_returns_503(api: tuple[FakeTable, FakeS3]) -> None:
    table, _ = api
    table.fail_query = True

    response = function_app.datasets_route(FakeRequest(method="GET"))

    assert response.status_code == 503
    assert _body(response)["error"] == "service_unavailable"


def test_invalid_limit_returns_400(api: tuple[FakeTable, FakeS3]) -> None:
    response = function_app.datasets_route(FakeRequest(method="GET", params={"limit": "500"}))

    assert response.status_code == 400
