# DataVault Data, API, and Security Contracts

## 1. Storage & Database Contracts

### DynamoDB Table
- **Partition Key (`PK`):** `owner_id` (string) — strictly constructed server-side from verified Entra JWT claims: `"{tid}:{oid}"`. Never accepted from client input.
- **Sort Key (`SK`):** `dataset_id` (string) — server-generated UUIDv4.
- **Core Attributes:**
  - `filename` (string, sanitized original filename)
  - `size_bytes` (number)
  - `status` (string: `PENDING` | `READY` | `FAILED` | `DELETING`)
  - `created_at` (ISO-8601 UTC string)
  - `updated_at` (ISO-8601 UTC string)
  - `object_key` (string: `uploads/{owner_id}/{dataset_id}.csv`)
  - `profile` (bounded map when `READY`): `row_count`, `column_count`, `columns` (bounded metadata with name + missing percentage)
  - `error_message` (sanitized string when `FAILED`, no raw CSV contents or stack traces)
- **Access Pattern Rule:** Always `Query` by `owner_id` (with pagination) or `GetItem` by `(owner_id, dataset_id)`. Never `Scan`. Use conditional `PutItem`/`UpdateItem`.

### S3 Object Storage
- **Object Key Pattern:** `uploads/{owner_id}/{dataset_id}.csv` (immutable per upload).
- **Security:** Block Public Access enabled, Bucket Owner Enforced, SSE-S3 encryption, TLS-only bucket policy, short lifecycle retention for disposable demo data.
- **Event Trigger:** `s3:ObjectCreated:*` filtered by prefix `uploads/` and suffix `.csv`.

## 2. CSV Limits & Profiling Rules

- **Max File Size:** `5 MiB` (`5,242,880` bytes)
- **Max Columns:** `100`
- **Max Data Rows:** `100,000`
- **Encoding & Parsing:** UTF-8 / UTF-8-BOM (`utf-8-sig`), parsed with Python `csv.reader(strict=True)`.
- **Validation Rules:**
  - Empty file (`0` bytes / no header): **reject** (`400` at API or `FAILED` in Lambda).
  - Headers must be non-empty and unique (reject whitespace-only or duplicate headers).
  - Every data row must match header column count (consistent row width).
  - Header-only CSV: valid, `row_count = 0`, `0%` missing per column.
  - Missing cells: empty string or whitespace-only cells counted toward per-column missing percentage.
  - Never log raw CSV cell data.
- **Content Rule:** Synthetic CSVs only; no PII.

## 3. Status Transitions

```text
  [API Upload] ──► PENDING ──► (Lambda Success) ──► READY
                      │
                      ├──► (Lambda Validation Error / Upload Failure) ──► FAILED
                      │
                      └──► (API Delete) ──► DELETING ──► [Deleted]
```

- Conditional Lambda updates may **only** transition an existing `PENDING` item (never recreate deleted items, never overwrite `READY` or `DELETING`).
- `DELETE /api/datasets/{id}` marks `DELETING` internally, deletes the S3 object, then deletes the DynamoDB item.

## 4. HTTP API Contract (Azure Functions)

| Endpoint | Auth Required | Success Status | Behavior |
| :--- | :---: | :---: | :--- |
| `GET /api/health` | No | `200` | Health status check (no secrets or cloud internals leaked) |
| `POST /api/datasets` | Yes (`access_as_user`) | `202` | Multipart CSV upload; enforces 5 MiB & format checks; creates `PENDING` before `PutObject`; returns `{ dataset_id, status }` |
| `GET /api/datasets` | Yes (`access_as_user`) | `200` | Paginated list of owner's dataset summaries |
| `GET /api/datasets/{id}` | Yes (`access_as_user`) | `200` | Owner-scoped detail (`metadata`, `status`, `profile`); `404` if missing or foreign |
| `GET /api/datasets/{id}/download` | Yes (`access_as_user`) | `200` | Returns short-lived (`~60s`) S3 presigned GET URL after ownership check |
| `DELETE /api/datasets/{id}` | Yes (`access_as_user`) | `200` / `204` | Marks `DELETING`, deletes S3 object then DynamoDB record |

### Standard Error Codes
- `400` — Malformed input / invalid CSV
- `401` — Missing, expired, or invalid Entra access token
- `403` — Insufficient scope (`access_as_user` missing) or unauthorized client
- `404` — Dataset unavailable (nonexistent or belongs to another `owner_id`)
- `413` — File exceeds `5 MiB` limit
- `503` — Transient AWS/Azure dependency failure

## 5. Configuration & IAM Boundaries

- **Public Frontend Build Settings:** `VITE_API_BASE_URL`, `VITE_TENANT_ID`, `VITE_SPA_CLIENT_ID`, `VITE_API_SCOPE`, `VITE_GA_MEASUREMENT_ID`.
- **Azure Function Nonsecret App Settings:** Key Vault URI, AWS region, S3 bucket name, DynamoDB table name, Entra tenant/API client ID.
- **Private Runtime Secrets:** AWS runtime IAM key pair stored exclusively in Azure Key Vault (`aws-runtime-credentials`), fetched via Function User-Assigned Managed Identity (`Key Vault Secrets User`) and cached in process memory only.
- **AWS Runtime IAM User Scope:** S3 object operations on `arn:aws:s3:::<bucket>/uploads/*` only; DynamoDB `GetItem`, `Query`, `PutItem`, `UpdateItem`, `DeleteItem` on project table only. No console password, no admin rights, no access key in Terraform state.
