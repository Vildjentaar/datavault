"""Environment-backed configuration for the DataVault API."""

from __future__ import annotations

import os
from dataclasses import dataclass

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_COLUMNS = 100
MAX_DATA_ROWS = 100_000


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable {name}.")
    return value


@dataclass(frozen=True)
class Settings:
    key_vault_uri: str
    aws_region: str
    s3_bucket: str
    table_name: str
    secret_name: str = "aws-runtime-credentials"  # noqa: S105 - secret name, not a value
    max_file_bytes: int = MAX_FILE_BYTES
    max_columns: int = MAX_COLUMNS
    max_data_rows: int = MAX_DATA_ROWS

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            key_vault_uri=_required("KEY_VAULT_URI"),
            aws_region=os.environ.get("AWS_REGION", "eu-north-1"),
            s3_bucket=_required("DATAVAULT_S3_BUCKET"),
            table_name=_required("DATAVAULT_TABLE_NAME"),
            secret_name=os.environ.get("AWS_RUNTIME_SECRET_NAME", "aws-runtime-credentials"),
        )
