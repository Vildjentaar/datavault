"""Unit tests validating synthetic CSV fixtures against DataVault contracts."""

from __future__ import annotations

from pathlib import Path

import pytest

from profiler import MAX_COLUMNS, MAX_FILE_BYTES, CsvValidationError, profile_csv_bytes

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_valid_demo_fixture_matches_rubric_expectations() -> None:
    result = profile_csv_bytes((FIXTURES_DIR / "valid_demo.csv").read_bytes())

    assert result.row_count == 3
    assert result.column_count == 3
    by_name = {col.name: col for col in result.columns}
    assert by_name["age"].missing_pct == 33.33
    assert by_name["department"].missing_pct == 0.0
    assert by_name["gpa"].missing_pct == 33.33


def test_missing_values_counts_empty_and_whitespace_cells() -> None:
    result = profile_csv_bytes((FIXTURES_DIR / "missing_values.csv").read_bytes())

    assert result.row_count == 4
    assert result.column_count == 4
    by_name = {col.name: col for col in result.columns}
    assert by_name["id"].missing_count == 0
    assert by_name["category"].missing_count == 1
    assert by_name["score"].missing_count == 1
    assert by_name["notes"].missing_count == 2


def test_header_only_fixture_returns_zero_rows_and_zero_missing() -> None:
    result = profile_csv_bytes((FIXTURES_DIR / "header_only.csv").read_bytes())

    assert result.row_count == 0
    assert result.column_count == 3
    assert all(col.missing_pct == 0.0 for col in result.columns)


@pytest.mark.parametrize(
    "fixture_name",
    ["empty.csv", "duplicate_headers.csv", "malformed.csv"],
)
def test_invalid_fixtures_are_rejected(fixture_name: str) -> None:
    payload = (FIXTURES_DIR / fixture_name).read_bytes()
    with pytest.raises(CsvValidationError):
        profile_csv_bytes(payload)


def test_oversized_payload_is_rejected() -> None:
    oversized = b"a,b\n" + (b"1,2\n" * ((MAX_FILE_BYTES // 4) + 10))
    assert len(oversized) > MAX_FILE_BYTES
    with pytest.raises(CsvValidationError, match="5 MiB"):
        profile_csv_bytes(oversized)


def test_excessive_column_count_is_rejected() -> None:
    headers = ",".join(f"col_{i}" for i in range(MAX_COLUMNS + 1))
    row = ",".join("1" for _ in range(MAX_COLUMNS + 1))
    payload = f"{headers}\n{row}\n".encode()
    with pytest.raises(CsvValidationError, match="100-column"):
        profile_csv_bytes(payload)
