# DataVault

Multi-cloud dataset management application built on **Azure** (React SPA static hosting, Azure Functions Python API, Microsoft Entra ID, Azure Key Vault) and **AWS** (Private S3, Event-triggered Python Lambda CSV profiler, DynamoDB).

## Project Status

Initialized from [DataVault_Cloud_Computing_Implementation_Plan.pdf](./DataVault_Cloud_Computing_Implementation_Plan.pdf).  
Progress is tracked against the authoritative [condensed six-phase plan](./DataVault_Implementation_Plan_Condensed.pdf) (Revision 2.0) in [TASKS.md](./TASKS.md), with the detailed 12-phase checklist as its decomposition.

Phase 03 (remote state + GitHub OIDC) is complete. Phase 04 (AWS data layer) is deployed and verified: private S3 uploads, DynamoDB metadata, and the S3-triggered Lambda CSV profiler. Phase 05 (Azure application infrastructure) is deployed: static website hosting, a Flex Consumption Python API with a user-assigned managed identity, and an RBAC Key Vault. The AWS runtime credential lives only in Key Vault. Phase 06 (backend REST API) is implemented: dataset upload/list/detail/download/delete with owner-scoped storage operations, a centralized identity boundary, and unit plus live integration coverage. Phase 07 (Microsoft Entra ID authentication) is deployed: the API validates real user access tokens and derives ownership only from `tid:oid`; the hosted MSAL interface at `https://stdatavaultwebca7926.z1.web.core.windows.net/` supports sign-in, API token acquisition and sign-out. Phase 08 (frontend) is deployed: login, dataset dashboard and detail views with upload, pagination, polling, download and delete. Interactive browser sign-in verification is pending a local operator. Phase 09 (GA4 analytics) is implemented in the frontend: consented `gtag.js` integration emits `dataset_uploaded` once after an accepted upload; GA4 property/stream creation and Realtime verification remain operator actions.

### Runtime credential (operator task)

The Function App reads `aws-runtime-credentials` from Key Vault through its managed identity. To rotate it:

1. Sign in with an identity holding `Key Vault Secrets Officer` on the vault (assign locally; CI is ABAC-limited to `Key Vault Secrets User`).
2. Create an access key for `datavault-prod-app-api` and pass the JSON (`AccessKeyId`, `SecretAccessKey`) to the Azure SDK's `SecretClient.set_secret` over stdin. Never use command arguments, temp files, logs, GitHub or Terraform.
3. Delete the new access key if insertion fails, then verify with `tests/integration/phase06_backend_harness.py` (Key Vault + AWS read) or an authenticated `GET /api/datasets`.

### Microsoft Entra configuration (public values only)

- API registration `datavault-api` (`297c449a-23d0-4a92-a2f0-9297a17e246c`), scope `api://297c449a-23d0-4a92-a2f0-9297a17e246c/access_as_user`.
- SPA registration `datavault-spa` (`e6aafbb2-c2e3-4093-83ad-840200ad5723`), redirect URIs `https://stdatavaultwebca7926.z1.web.core.windows.net/` and `http://localhost:5173/`.
- Frontend build variables: `VITE_API_BASE_URL`, `VITE_TENANT_ID`, `VITE_SPA_CLIENT_ID`, `VITE_API_SCOPE`.
- The `infra/identity/` stack is applied by an authorized operator with remote state; neither registration has a client secret.

### Browser verification (local operator)

Open `https://stdatavaultwebca7926.z1.web.core.windows.net/` in a private window and sign in with a permitted Entra account. Then:

1. Upload `tests/fixtures/valid_demo.csv`; wait for `READY` (3 rows, 3 columns; `age`/`gpa` 33.33%, `department` 0%).
2. Download the dataset and compare bytes with the original (for example `certutil -hashfile <file> SHA256`).
3. Delete the dataset and confirm it disappears from the list.
4. Upload `tests/fixtures/malformed.csv` and confirm a `FAILED` status with a sanitized message.
5. Sign out and confirm the dashboard is no longer shown.

### Google Analytics 4 (operator setup)

GA4 is configured manually because no Google Analytics access exists in the agent environment:

1. Create a GA4 property named **DataVault** and a web data stream for `https://stdatavaultwebca7926.z1.web.core.windows.net/`.
2. Set GitHub variable `VITE_GA_MEASUREMENT_ID` to the `G-...` measurement ID and rerun the deploy workflow.
3. In the stream settings, disable **Enhanced measurement** (especially page changes), because hash-routed dataset detail URLs contain dataset identifiers. The app also sets `send_page_view: false`.
4. In a private window, sign in, choose **Allow analytics**, and upload `tests/fixtures/valid_demo.csv`; confirm `dataset_uploaded` in GA4 Realtime. A rejected upload must not add another event.

Only `file_type` and a coarse `size_bucket` are sent; filenames, dataset/owner IDs, emails, tokens, URLs, CSV contents and profiles are never sent.

## Repository Layout

```text
.
├── .github/workflows/          # GitHub Actions PR and deploy workflows (manual reviewed destroy)
├── backend/                    # Azure Functions Python v2 REST API
├── docs/                       # Environment evidence, architecture, contracts, verification
├── frontend/                   # React / TypeScript / Vite SPA
├── functions/dataset_profiler/ # AWS Lambda CSV profiler
├── infra/
│   ├── bootstrap/
│   │   ├── aws/                # AWS budget, encrypted S3 state bucket, GitHub OIDC trust & roles
│   │   └── azure/              # Azure budget, keyless state storage, Entra OIDC identities & RBAC
│   ├── identity/               # Separate operator-applied Entra SPA/API app registration stack
│   ├── aws/                    # Private S3, DynamoDB, Lambda, runtime IAM user (remote S3 state)
│   └── azure/                  # Static website, Flex Consumption Functions, Key Vault, RBAC (remote Blob state)
├── tests/
│   ├── fixtures/               # Synthetic CSV test fixtures (no PII)
│   ├── integration/            # Live cloud integration tests
│   └── unit/                   # Unit tests for API and Lambda profiler
├── TASKS.md                    # Condensed 6-phase checklist + detailed 12-phase tasks
├── DataVault_Cloud_Computing_Implementation_Plan.pdf
└── DataVault_Implementation_Plan_Condensed.pdf
```

## Key Documentation

- [TASKS.md](./TASKS.md) — Authoritative condensed 6-phase roadmap with the detailed 12-phase decomposition and exit gates
- [DataVault_Implementation_Plan_Condensed.pdf](./DataVault_Implementation_Plan_Condensed.pdf) — Condensed implementation plan, Revision 2.0 (11 Dec 2026)
- [docs/environment.md](./docs/environment.md) — Tooling versions, selected regions, account checks, and budget alerts
- [docs/architecture.md](./docs/architecture.md) — Multi-cloud service boundaries and resource ownership
- [docs/bootstrap-oidc.md](./docs/bootstrap-oidc.md) — Phase 03 remote state migration, OIDC trust matrix, and CI variables
- [docs/contracts.md](./docs/contracts.md) — DynamoDB schema, S3 key pattern, CSV limits, API endpoints, and IAM boundaries

## Entra Identity Dependency Note (`3.05`)

Microsoft Entra SPA and API registrations are isolated in `infra/identity/` (remote state key `identity/azure/terraform.tfstate`) so GitHub Actions deploy identities never require Microsoft Graph directory/application write privileges. An authorized operator applies `infra/identity/` in Phase 07 and updates `spa_redirect_uris` with the exact HTTPS static website origin produced by Phase 05 (`infra/azure/`).

## Local Development & Verification Commands

### Python Backend & CSV Profiler
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements-dev.txt
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\pytest.exe
```

### React / TypeScript Frontend
```powershell
cd frontend
npm ci
npm run lint
npm run typecheck
npm test
npm run build
```

### Terraform Static Checks (Offline / Backend Disabled)
```powershell
terraform fmt -check -recursive infra/
foreach ($s in @('infra/bootstrap/aws', 'infra/bootstrap/azure', 'infra/identity', 'infra/aws', 'infra/azure')) {
  terraform "-chdir=$s" init -backend=false -lockfile=readonly
  terraform "-chdir=$s" validate
}
```
