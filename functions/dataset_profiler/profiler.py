"""Deterministic CSV contract validator and bounded dataset profiler."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Any

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MiB
MAX_COLUMNS = 100
MAX_DATA_ROWS = 100_000


class CsvValidationError(ValueError):
    """Raised when an uploaded CSV violates DataVault format or size contracts."""


@dataclass(frozen=True)
class ColumnProfile:
    name: str
    missing_count: int
    missing_pct: float


@dataclass(frozen=True)
class DatasetProfile:
    size_bytes: int
    row_count: int
    column_count: int
    columns: tuple[ColumnProfile, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "size_bytes": self.size_bytes,
            "row_count": self.row_count,
            "column_count": self.column_count,
            "columns": [
                {
                    "name": col.name,
                    "missing_count": col.missing_count,
                    "missing_pct": col.missing_pct,
                }
                for col in self.columns
            ],
        }


def profile_csv_bytes(raw_bytes: bytes) -> DatasetProfile:
    """Validate and profile a UTF-8 / UTF-8-BOM CSV payload without logging cell data."""
    size_bytes = len(raw_bytes)
    if size_bytes == 0:
        raise CsvValidationError("CSV file is empty.")
    if size_bytes > MAX_FILE_BYTES:
        raise CsvValidationError("CSV file exceeds the 5 MiB maximum size limit.")

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvValidationError("CSV file must be valid UTF-8 or UTF-8-BOM.") from exc

    if not text.strip():
        raise CsvValidationError("CSV file contains no header row.")

    stream = io.StringIO(text, newline="")
    reader = csv.reader(stream, strict=True)

    try:
        raw_headers = next(reader)
    except StopIteration as exc:
        raise CsvValidationError("CSV file contains no header row.") from exc
    except csv.Error as exc:
        raise CsvValidationError("Malformed CSV header formatting.") from exc

    if not raw_headers:
        raise CsvValidationError("CSV header row cannot be empty.")
    if len(raw_headers) > MAX_COLUMNS:
        raise CsvValidationError("CSV exceeds the 100-column limit.")

    headers: list[str] = []
    seen_headers: set[str] = set()
    for header in raw_headers:
        cleaned = header.strip()
        if not cleaned:
            raise CsvValidationError("CSV headers must be non-empty.")
        if cleaned in seen_headers:
            raise CsvValidationError("CSV headers must be unique.")
        seen_headers.add(cleaned)
        headers.append(cleaned)

    column_count = len(headers)
    missing_counts = [0] * column_count
    row_count = 0

    try:
        for row in reader:
            if len(row) != column_count:
                raise CsvValidationError("Inconsistent CSV row width detected.")
            row_count += 1
            if row_count > MAX_DATA_ROWS:
                raise CsvValidationError("CSV exceeds the 100,000 data-row limit.")
            for idx, cell in enumerate(row):
                if not cell.strip():
                    missing_counts[idx] += 1
    except csv.Error as exc:
        raise CsvValidationError("Malformed CSV record formatting.") from exc

    columns = tuple(
        ColumnProfile(
            name=name,
            missing_count=missing_counts[idx],
            missing_pct=(
                0.0 if row_count == 0 else round((missing_counts[idx] / row_count) * 100, 2)
            ),
        )
        for idx, name in enumerate(headers)
    )

    return DatasetProfile(
        size_bytes=size_bytes,
        row_count=row_count,
        column_count=column_count,
        columns=columns,
    )
