# Synthetic Test Fixtures

All fixtures in this directory contain synthetic, non-PII data only.

- `valid_demo.csv` — Minimum live-demo fixture from the implementation plan (`3` rows, `3` columns; `age` and `gpa` missing `33.33%` each, `department` missing `0%`).
- `missing_values.csv` — Synthetic rows including empty and whitespace-only cells.
- `header_only.csv` — Valid header with `0` data rows (`0%` missing).
- `malformed.csv` — Inconsistent row width and unclosed quotes.
- `duplicate_headers.csv` — Duplicate column header (`id`).
- `empty.csv` — Zero-byte file (must be rejected).
- **Oversized (>5 MiB) fixture:** Generate dynamically during test execution rather than committing a large file to Git (e.g., `python -c "print('a,b'); print(('1,2\n' * 1500000))"`).
