# DataVault

Multi-cloud dataset management application built on **Azure** (React SPA static hosting, Azure Functions Python API, Microsoft Entra ID, Azure Key Vault) and **AWS** (Private S3, Event-triggered Python Lambda CSV profiler, DynamoDB).

## Project Status

Initialized from [DataVault_Cloud_Computing_Implementation_Plan.pdf](./DataVault_Cloud_Computing_Implementation_Plan.pdf).  
Progress is tracked against the authoritative [condensed six-phase plan](./DataVault_Implementation_Plan_Condensed.pdf) (Revision 2.0) in [TASKS.md](./TASKS.md), with the detailed 12-phase checklist as its decomposition.

Phases 01–11 are complete. The deployed system is operator-verified: interactive Microsoft Entra sign-in and redirect, browser CSV upload and profiling, download with byte-equivalence, deletion, malformed-CSV failure handling, sign-out, and the GA4 `dataset_uploaded` event in Realtime all pass. Live cross-user isolation remains unverified because only one permitted Entra account is available. The final demonstration recording and Phase 12 submission/teardown are outstanding.

### Defects resolved during operator verification

- **MSAL `block_nested_popups`** — the popup redirect URI loaded the full React app instead of an inert redirect bridge. Fixed by adding the MSAL v5 bridge page and updating SPA redirect URIs (PR #27, deploy `48887382295`).
- **GA4 events queued but not sent** — the wrapper pushed ordinary arrays into `dataLayer`, while gtag.js dispatches only `Arguments` objects. Fixed by using the documented wrapper and adding Consent Mode state (PR #28, deploy `48897197730`).
- **GA4 measurement ID mismatch** — the repository variable initially held `G-ZG8QWWSJRV`; it was corrected to the production value `G-TY6Y7Q0HRB`, after which the Realtime event was observed.

### Runtime credential (operator task)

The Function App reads `aws-runtime-credentials` from Key Vault through its managed identity. To rotate it:

1. Sign in with an identity holding `Key Vault Secrets Officer` on the vault (assign locally; CI is ABAC-limited to `Key Vault Secrets User`).
2. Create an access key for `datavault-prod-app-api` and pass the JSON (`AccessKeyId`, `SecretAccessKey`) to the Azure SDK's `SecretClient.set_secret` over stdin. Never use command arguments, temp files, logs, GitHub or Terraform.
3. Delete the new access key if insertion fails, then verify with `tests/integration/phase06_backend_harness.py` (Key Vault + AWS read) or an authenticated `GET /api/datasets`.

### Microsoft Entra configuration (public values only)

- API registration `datavault-api` (`297c449a-23d0-4a92-a2f0-9297a17e246c`), scope `api://297c449a-23d0-4a92-a2f0-9297a17e246c/access_as_user`.
- SPA registration `datavault-spa` (`e6aafbb2-c2e3-4093-83ad-840200ad5723`), redirect URIs `https://stdatavaultwebca7926.z1.web.core.windows.net/redirect.html` and `http://localhost:5173/redirect.html`.
- Frontend build variables: `VITE_API_BASE_URL`, `VITE_TENANT_ID`, `VITE_SPA_CLIENT_ID`, `VITE_API_SCOPE`, `VITE_GA_MEASUREMENT_ID`.
- The `infra/identity/` stack is applied by an authorized operator with remote state; neither registration has a client secret.

### Browser verification (operator-confirmed)

The operator completed the workflow at `https://stdatavaultwebca7926.z1.web.core.windows.net/`:

- Entra sign-in and automatic redirect: **pass**
- Upload and profile view, download byte-equivalence, deletion, malformed-CSV `FAILED` presentation and sign-out: **pass**
- GA4 Realtime `dataset_uploaded`: **pass** with `G-TY6Y7Q0HRB`
- Live cross-user isolation: **not tested** (single permitted Entra account)

The re-verification procedure remains: sign in, upload `tests/fixtures/valid_demo.csv`, expect `READY` with 3 rows / 3 columns and `age`/`gpa` 33.33%, `department` 0%; download and compare bytes; delete; upload `tests/fixtures/malformed.csv` and expect `FAILED`; sign out.

### Google Analytics 4 (manual management)

GA4 is managed manually because no Terraform provider is in scope:

- The **DataVault** property and web stream for the static website exist.
- The production measurement ID is `G-TY6Y7Q0HRB`, configured through repository variable `VITE_GA_MEASUREMENT_ID`. The earlier `G-ZG8QWWSJRV` value was a mismatch and was corrected there.
- Enhanced measurement is disabled (especially page changes), because hash-routed detail URLs contain dataset identifiers. The app also sets `send_page_view: false`, sanitizes `page_location` to origin + pathname, and keeps advertising signals denied.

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
- GA4 property and web-stream creation (managed manually outside Terraform).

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
| 2 | Web frontend | React/Vite/MSAL hash views | **Verified** | Operator confirmed sign-in/redirect, upload/profile, download, delete, malformed handling and sign-out |
| 3 | Backend API | Five dataset endpoints + health | **Verified** | 48 Python tests; complete browser workflow operator-confirmed |
| 4 | Database | DynamoDB `owner_id`/`dataset_id` | **Live** | `PENDING` → `READY`/`FAILED`, download and deletion verified |
| 5 | Event processing | S3 `ObjectCreated` → Lambda conditional update | **Live** | Real S3 upload invoked Lambda; duplicate/post-delete events safe |
| 6 | Private object storage | S3 Block Public Access 4/4, SSE-S3, TLS-only | **Live** | Anonymous GET `403`; bucket configuration inspected |
| 7 | Secrets management | Key Vault RBAC + Function managed identity | **Live** | Cross-cloud health passed; no key material in state or GitHub |
| 8 | Authentication & authorization | Entra JWT validation, `tid:oid` ownership | **Verified (single user)** | Operator sign-in passed; 12 token tests; live cross-user isolation not tested (single account) |
| 9 | GA4 analytics | Consented `gtag.js`, `dataset_uploaded` | **Verified** | Realtime event observed with `G-TY6Y7Q0HRB`; 28 frontend tests |
| 10 | Terraform + remote state | S3/Azure Blob backends; app and identity stacks | **Live** | AWS, Azure and identity plans report no changes; state private/encrypted/versioned |
| 11 | GitHub Actions + OIDC | Two workflows: PR plans, main deploy | **Live** | Runs 48851846676, 48871024502; negative OIDC run 48795666800 |

**Cost:** Azure Cost Management reports **< USD 0.01** total expenditure for December 2026, with the `datavault-monthly-budget` budget at **USD 5**. AWS actual expenditure was **USD 0**. Combined reported spend is comfortably below the **USD 30** assignment limit.

## Operator Verification Results

Completed by the operator at the deployed site:

| Check | Result |
| :--- | :--- |
| Entra sign-in + automatic redirect | **Pass** |
| Upload + profile viewing | **Pass** |
| Download byte-equivalence | **Pass** |
| Deletion | **Pass** |
| Malformed CSV → `FAILED` presentation | **Pass** |
| Sign-out removes dashboard access | **Pass** |
| GA4 Realtime `dataset_uploaded` | **Pass** (`G-TY6Y7Q0HRB`) |
| Azure cost / budget | **< USD 0.01** (Dec 2026); budget **USD 5** |
| AWS cost | **USD 0** actual |
| Live cross-user isolation | **Not tested** — single permitted account |

Notes:

- The GA4 measurement ID was initially wrong (`G-ZG8QWWSJRV`); repository variable `VITE_GA_MEASUREMENT_ID` now holds `G-TY6Y7Q0HRB`.
- A manual analytics network-payload inspection was not separately reported. Automated tests assert that only `file_type` and `size_bucket` are sent and that `page_location` excludes hash-routed dataset IDs.
- Cross-user isolation remains covered by automated owner-isolation tests only.

## Submission Readiness

Completed: architecture, deployment/configuration instructions, assessment matrix, evidence links, manual exceptions, limitations and cost figures.

Missing mandatory deliverables / outstanding actions:

- Final demonstration recording (≤10 minutes) and a public video link in the README.
- Instructor repository access and video destination confirmation.
- Member contributions section, if required by the assignment (no contribution data was invented).
- Redacted GA4 Realtime/browser evidence artifacts, if the rubric requires them in-repo.
- Live cross-user isolation, retained as a documented limitation pending a second permitted Entra account.
- Phase 12 teardown after submission.

No recording has been created and no resources have been destroyed.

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
