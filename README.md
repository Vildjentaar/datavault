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

## Operations

### Deploy application changes
1. Branch, commit and open a PR. `pull-request.yml` runs Python/frontend tests, lint/format/typecheck/build, Gitleaks, Terraform validation and both cloud plans (trusted same-repo PRs only).
2. Merge to `main`. `deploy.yml` applies the AWS stack, applies Azure, deploys the Function package and frontend, and smoke-tests the website, health endpoint and unauthenticated `401`.

### Redeploy the frontend after GA4 setup
Set repository variable `VITE_GA_MEASUREMENT_ID`, then run `gh workflow run deploy.yml` (or merge any change). The public measurement ID is injected at build time.

### Roll back a defective commit
Run `git revert <sha>` on a branch, open a PR and merge after checks; the same pipeline redeploys. Do not rewrite Terraform state manually.

### Manual destroy after submission
Disable the deploy workflow, revoke the AWS runtime access key, empty the S3/static/Function storage, then run reviewed `terraform plan -destroy` / `terraform apply -destroy` for `infra/azure` and `infra/aws`. Remove bootstrap and identity resources last, and check both billing dashboards for residual charges. There is intentionally no destroy workflow.

### Manual exceptions
- AWS runtime access-key issuance and Key Vault insertion (CI explicitly denies `iam:CreateAccessKey`).
- Local operator application of `infra/identity/` (Microsoft Graph permissions are not granted to CI).
- Operator `Key Vault Secrets Officer` assignment (CI is ABAC-limited to `Key Vault Secrets User`).
- GA4 property and web-stream creation (pending operator; no Google Analytics access here).

### Reproducibility
Lockfiles: `frontend/package-lock.json`, `infra/*/.terraform.lock.hcl`, `requirements-dev.txt` and `backend/requirements.txt`. Configuration examples: `frontend/.env.example`, `backend/local.settings.json.example` and `infra/*/backend.hcl.example`.

## Deployment Evidence

- PR checks + both cloud plans: [run 48851846676](https://github.com/Vildjentaar/datavault/actions/runs/48851846676)
- Main OIDC deploy (Function, frontend, smoke tests): [run 48871024502](https://github.com/Vildjentaar/datavault/actions/runs/48871024502) (commit `2a5c432`)
- AWS data-layer/Lambda deployment: [run 48800521441](https://github.com/Vildjentaar/datavault/actions/runs/48800521441)
- Negative OIDC trust test (non-`main` branch rejected by AWS and Azure): [run 48795666800](https://github.com/Vildjentaar/datavault/actions/runs/48795666800)

## Assessment Matrix (Phase 11)

| # | Component | Implementation | Verification | Evidence |
| :-- | :--- | :--- | :--- | :--- |
| 1 | Multi-cloud integration | Azure Functions API + AWS S3/DynamoDB/Lambda | **Live** | Phase 06 live harness; Phase 07 token workflow; TASKS 6.06/7.06 |
| 2 | Web frontend | React/Vite/MSAL hash views | **Partial** | HTTPS site `200`; interactive browser workflow outstanding (Phase 08 gate) |
| 3 | Backend API | Five dataset endpoints + health | **Automated + live (API)** | 48 Python tests; live authenticated upload/list/detail/download/delete; browser UI outstanding |
| 4 | Database | DynamoDB `owner_id`/`dataset_id` | **Live** | `PENDING` → `READY`/`FAILED`, download and deletion verified in Phases 04–07 |
| 5 | Event processing | S3 `ObjectCreated` → Lambda conditional update | **Live** | Real S3 upload invoked Lambda; duplicate/post-delete events safe |
| 6 | Private object storage | S3 Block Public Access 4/4, SSE-S3, TLS-only | **Live** | Anonymous GET `403`; bucket configuration inspected |
| 7 | Secrets management | Key Vault RBAC + Function managed identity | **Live** | Deep health returned `keyVault: ok` / `aws: ok`; no key material in state or GitHub |
| 8 | Authentication & authorization | Entra JWT validation, `tid:oid` ownership | **Partial** | 12 token-validation tests + live single-user token; live cross-user isolation outstanding |
| 9 | GA4 analytics | Consented `gtag.js`, `dataset_uploaded` | **Partial** | 20 frontend tests; property/Realtime evidence outstanding (Phase 09 gate) |
| 10 | Terraform + remote state | S3/Azure Blob backends; app and identity stacks | **Live** | AWS, Azure and identity plans report no changes; state private/encrypted/versioned |
| 11 | GitHub Actions + OIDC | Two workflows: PR plans, main deploy | **Live** | Runs 48851846676, 48871024502; negative OIDC run 48795666800 |

**Cost and submission:** AWS Cost Explorer reports USD 0 actual cost with two USD 5 budgets. Azure subscription cost could not be read (Cost Management returned `429`), and no Azure budget was returned by the API, so Azure actuals must be checked by the operator. The USD 30 limit is therefore **not yet confirmed** for Azure.

## Operator Verification Checklist

Complete this in a private browser window unless noted.

1. **GA4 setup:** Create the **DataVault** property and a web stream for `https://stdatavaultwebca7926.z1.web.core.windows.net/`. Disable Enhanced Measurement (especially page changes). Set repository variable `VITE_GA_MEASUREMENT_ID=G-...` and run `gh workflow run deploy.yml`.
2. **Interactive sign-in:** Open the site and sign in with a permitted Entra account, granting consent if prompted. *Accept:* the dashboard appears; after sign-out it is no longer accessible.
3. **Valid upload:** Upload `tests/fixtures/valid_demo.csv`. *Accept:* the dataset appears and the detail view becomes `READY` with **3 rows, 3 columns**, `age` **33.33%**, `department` **0%**, `gpa` **33.33%** missing.
4. **Download:** Click Download. *Accept:* the saved file is byte-identical to the fixture (`certutil -hashfile <file> SHA256` or `fc /b`).
5. **Delete:** Confirm deletion. *Accept:* the record disappears from the list and its detail is no longer available.
6. **Invalid uploads:** Upload `tests/fixtures/malformed.csv`. *Accept:* the detail shows `FAILED` with a sanitized message. Synchronous rejects (empty file, >5 MiB, >100 columns, >100,000 rows) show an API error and create no dataset.
7. **GA4 consent + Realtime:** Choose **Allow analytics**, upload another valid CSV, and open GA4 Realtime. *Accept:* exactly one `dataset_uploaded` event with `file_type=csv` and a coarse `size_bucket`. Reject an upload and confirm no additional success event.
8. **Payload inspection:** In DevTools → Network, inspect the Google Analytics request parameters. *Accept:* no filename, dataset/owner ID, email, bearer token, presigned URL, CSV content or profile. Specifically confirm automatically populated `page_location` (and any `dl`/`dp`) does **not** contain `#/datasets/<id>`; if it does, sanitize the GA4 page location before sign-off.
9. **Cross-user isolation (if a second permitted account exists):** Keep user A's dataset. Sign in as user B and attempt detail, download and delete. *Accept:* all return `404`. Then sign back in as A and clean up. If no second account exists, record the limitation.
10. **Cost:** Review Azure Cost Management and AWS Billing/Cost Explorer, including credits and forecast. *Accept:* actual plus projected spend stays below USD 30 and both USD 5 budget alerts are active. Record figures and screenshots.

## Submission Readiness

The README contains the architecture, deployment and configuration instructions, assessment evidence, manual exceptions and known limitations. Remaining blockers to recording the final demonstration are:

- Interactive browser sign-in and the full browser dataset workflow.
- GA4 property/stream configuration and Realtime evidence, including payload inspection for identifying fields.
- Azure actual-cost evidence (and confirmation of the Azure budget).
- Live cross-user isolation if a second permitted Entra account is available.

No recording was created and no resources were destroyed in this phase.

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
