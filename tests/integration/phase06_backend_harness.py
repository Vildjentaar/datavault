"""Authorized local integration harness for the Phase 06 backend.

Requires an Azure CLI login that can read the Key Vault secret. It injects a
local Identity directly into the service layer (no HTTP identity bypass) and
uses the restricted AWS runtime credential from Key Vault.

Run:
    .venv\\Scripts\\python.exe tests/integration/phase06_backend_harness.py
"""

from __future__ import annotations

import os
import sys
import time
import urllib.request
from pathlib import Path
from uuid import uuid4

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from azure.identity import AzureCliCredential  # noqa: E402

from config import Settings  # noqa: E402
from errors import NotFoundError  # noqa: E402
from identity import Identity  # noqa: E402
from services import datasets  # noqa: E402
from services.aws import get_clients  # noqa: E402

FIXTURES = REPO_ROOT / "tests" / "fixtures"
POLL_TIMEOUT_SECONDS = 90


def _settings() -> Settings:
    return Settings(
        key_vault_uri=os.environ.get(
            "KEY_VAULT_URI", "https://kv-datavault-ca7926.vault.azure.net/"
        ),
        aws_region=os.environ.get("AWS_REGION", "eu-north-1"),
        s3_bucket=os.environ.get("DATAVAULT_S3_BUCKET", "datavault-prod-data-879145756466"),
        table_name=os.environ.get("DATAVAULT_TABLE_NAME", "datavault-prod-datasets"),
    )


def _poll_result(settings: Settings, identity: Identity, dataset_id: str, table: object) -> dict:
    deadline = time.time() + POLL_TIMEOUT_SECONDS
    while time.time() < deadline:
        item = datasets.get_dataset(settings, identity, dataset_id, table)
        if item["status"] in {"READY", "FAILED"}:
            return item
        time.sleep(3)
    raise RuntimeError(f"Timed out waiting for dataset {dataset_id} to finish profiling.")


def _download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=30) as response:  # noqa: S310 - short-lived S3 URL
        return response.read()


def _cleanup(settings: Settings, identity: Identity, table: object, s3: object) -> None:
    try:
        listing = datasets.list_datasets(settings, identity, table, limit=50)
        for item in listing["items"]:
            datasets.delete_dataset(settings, identity, item["dataset_id"], table, s3)
    except Exception as exc:
        print(f"cleanup skipped: {type(exc).__name__}")


def main() -> int:
    settings = _settings()
    table, s3 = get_clients(settings, credential=AzureCliCredential())
    identity = Identity(f"integration-{uuid4().hex[:8]}")
    results: list[str] = []

    try:
        valid = (FIXTURES / "valid_demo.csv").read_bytes()
        created = datasets.upload_dataset(settings, identity, "valid_demo.csv", valid, table, s3)
        item = _poll_result(settings, identity, created["dataset_id"], table)
        assert item["status"] == "READY", item["status"]
        profile = item["profile"]
        assert profile["row_count"] == 3
        assert profile["column_count"] == 3
        by_name = {column["name"]: column for column in profile["columns"]}
        assert float(by_name["age"]["missing_pct"]) == 33.33
        assert float(by_name["department"]["missing_pct"]) == 0.0
        assert float(by_name["gpa"]["missing_pct"]) == 33.33

        download = datasets.create_download_url(
            settings, identity, created["dataset_id"], table, s3
        )
        assert download["expires_in"] == 60
        assert _download(download["download_url"]) == valid

        datasets.delete_dataset(settings, identity, created["dataset_id"], table, s3)
        try:
            datasets.get_dataset(settings, identity, created["dataset_id"], table)
        except NotFoundError:
            pass
        else:
            raise AssertionError("Deleted dataset is still retrievable.")
        results.append(
            "valid CSV: upload -> S3 event -> READY profile -> byte-equal download -> delete"
        )

        malformed = (FIXTURES / "malformed.csv").read_bytes()
        created = datasets.upload_dataset(settings, identity, "malformed.csv", malformed, table, s3)
        item = _poll_result(settings, identity, created["dataset_id"], table)
        assert item["status"] == "FAILED", item["status"]
        assert item.get("error_message")
        datasets.delete_dataset(settings, identity, created["dataset_id"], table, s3)
        results.append("malformed CSV: upload -> S3 event -> FAILED record -> delete")
    finally:
        _cleanup(settings, identity, table, s3)

    for result in results:
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
