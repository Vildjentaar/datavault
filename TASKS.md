# DataVault Implementation Task List

Source plan: [DataVault_Implementation_Plan_Condensed.pdf](./DataVault_Implementation_Plan_Condensed.pdf) (**Revision 2.0 | 11 December 2026 — authoritative**).  
Detailed reference: [DataVault_Cloud_Computing_Implementation_Plan.pdf](./DataVault_Cloud_Computing_Implementation_Plan.pdf) (Version 1.0 | 10 December 2026).

> **Guardrails & Operating Rules**
> - The authoritative grading contract is the **condensed six-phase plan** (Revision 2.0). The 12-phase checklist below is its detailed decomposition; report progress against both.
> - Complete phases **in order** and treat each **Exit Gate** as a strict stop/go checkpoint.
> - **Do not provision cloud resources** until both account budgets (USD 5/account) and entitlement checks are complete (Phase 1).
> - Keep total project cost **below USD 30** using permitted free tiers, offers, and credits.
> - Enforce narrow dataset limits: **5 MiB max**, **100 columns max**, **100,000 data rows max**, **synthetic CSVs only** (no PII).
> - Never commit secrets, credentials, tokens, `.env*`, `local.settings.json`, `.terraform/`, `*.tfstate*`, or `*.tfplan`.
> - Capture redacted evidence continuously as each phase completes.

---

## Roadmap Overview

The authoritative plan is the **condensed six-phase** structure (Revision 2.0). The detailed 12-phase checklist below decomposes it into executable tasks.

| Condensed phase (Rev 2.0) | Detailed phases | Workstream | Milestone |
| :--- | :--- | :--- | :--- |
| **1 — Accounts, repository, deployment bootstrap** | 01–03 | Budgets, tools, repo, Terraform remote state, GitHub OIDC | Both clouds accessible, budgets active, remote state + OIDC CI |
| **2 — Deploy AWS and Azure infrastructure** | 04–05 | Private S3/DynamoDB/Lambda; static website, Functions, Key Vault | Real S3→Lambda path, keyless Azure hosting, health endpoint |
| **3 — Implement API and event processing** | 04.03–04.05, 06 | Functions HTTP API + Lambda profiler | Upload→PENDING→READY→download/delete with owner isolation |
| **4 — Authentication, browser UI, analytics** | 07–09 | Entra SPA/API, React UI, GA4 | Real sign-in, full hosted workflow, `dataset_uploaded` in Realtime |
| **5 — Complete GitHub Actions CI/CD** | 10 | PR plans + main deploy, OIDC only, health checks | Trusted PR plans both stacks; merge deploys both clouds |
| **6 — Demonstrate, submit, clean up** | 11–12 | Evidence matrix, costs, video, teardown | Every rubric item evidenced; ≤10-minute video; resources destroyed |

---

## Phase 01 of 12 — Prepare accounts and tools *(Condensed Phase 1)*

**Prerequisites:** Project instructions and access to a Windows development computer.  
**Objective:** Confirm eligibility, permissions, and cost controls before creating any application infrastructure.

- [x] **1.01 Verify Azure subscription** — Sign in to the Azure portal, identify active subscription and tenant, verify credit balance and expiry, and check permissions for resource groups, role assignments, and Entra app registrations (use Azure for Students where available).
- [x] **1.02 Verify AWS account** — Create/access AWS account, enable MFA, record account ID, verify Free Tier plan/credit balance and availability of S3, Lambda, DynamoDB, IAM, and Budgets; use a privileged non-root identity for bootstrap (never root access keys).
- [x] **1.03 Create budget alerts first** — Both Azure and AWS USD 5/month budget alerts configured (`infra/bootstrap/{azure,aws}/` budget-only Terraform stacks ready for state/import in Phase 03).
- [x] **1.04 Select regions and limits** — Selected Azure `swedencentral` (Flex Consumption compatible) and AWS `eu-north-1` (Stockholm), with single-region co-location and regional cost envelope documented in `docs/environment.md`.
- [x] **1.05 Install tooling** — Install Git, GitHub CLI (optional), Terraform, Azure CLI, AWS CLI v2, Python (supported by both Azure Functions and AWS Lambda runtimes), Node.js LTS, and Azure Functions Core Tools v4; use PowerShell or WSL consistently and verify versions (`git --version`, `terraform version`, `az version`, `aws --version`, `python --version`, `node --version`, `npm --version`, `func --version`).
- [x] **1.06 Verify local cloud access** — Verified Azure Portal/Cloud Shell + Entra app registration access and AWS MFA non-root identity; recorded nonsecret environment selections in `docs/environment.md`.
- [ ] **1.07 Record Phase 01 evidence** *(In progress: `docs/environment.md` completed; save redacted Azure & AWS budget screenshots in `docs/evidence/`)* — Create `docs/environment.md` with tool versions, selected regions, account plan/credit expiry, permission checklist, and redacted budget screenshots (no credentials or tokens).
- [ ] **Exit Gate 01:** *(Ready once budget alert email subscriptions are confirmed and redacted screenshots are saved in `docs/evidence/`)* Both providers accessible with verified identities; both budget alerts configured; required services and Entra permissions available; local tools run successfully.

---

## Phase 02 of 12 — Initialize repository and contracts *(Condensed Phase 1)*

**Prerequisites:** Phase 01 complete; GitHub access available.  
**Objective:** Establish a reproducible monorepo, development conventions, and explicit application interfaces.

- [x] **2.01 Create repository** — Initialized private `datavault` repository on GitHub (`Vildjentaar/datavault`) with `main` default branch and feature-branch PR workflow.
- [x] **2.02 Create layout** — Add `frontend/`, `backend/`, `functions/dataset_profiler/`, `infra/bootstrap/{azure,aws}/`, `infra/{azure,aws}/`, `tests/{unit,integration,fixtures}/`, `docs/`, `.github/workflows/`, plus initial `README.md` and `docs/architecture.md`.
- [x] **2.03 Pin dependencies** — Defined Python `3.12` (`.python-version`, `pyproject.toml`), Node `22` (`.nvmrc`, `frontend/package.json`), and Terraform `>= 1.10.0` with `hashicorp/aws ~> 5.0` and `hashicorp/azurerm ~> 4.0`; committed `.terraform.lock.hcl` across all 4 stacks, `frontend/package-lock.json`, `backend/requirements.txt`, `functions/dataset_profiler/requirements.txt`, and `requirements-dev.txt`.
- [x] **2.04 Implement hygiene** — Configured `.gitignore` (with sanitized `.example` files only), `.gitleaks.toml` secret scanning, `ruff` + `eslint` checks, and reviewed untracked files to confirm no secrets, state, `*.tfvars`, `.venv/`, or `node_modules/` are tracked.
- [x] **2.05 Specify contracts** — Document in `docs/contracts.md`: DynamoDB keys (`owner_id = tid:oid`, `dataset_id`) and fields, S3 key pattern (`uploads/{owner_id}/{dataset_id}.csv`), CSV restrictions (5 MiB, 100 columns, 100k rows), status transitions, error codes, endpoint schema, and IAM boundaries; add synthetic fixtures (`valid`, `missing values`, `header-only`, `malformed`, `duplicate headers`, `oversized`, no PII).
- [x] **2.06 Establish local checks & first PR** — Created minimal backend/profiler unit tests (`9 passed`), frontend lint/typecheck/tests/build, Terraform static checks, and `.github/workflows/pull-request.yml`; verified all 4 CI jobs passed on PR #1 and merged into `main`.
- [x] **Exit Gate 02:** Fresh clone installs dependencies and passes initial checks; no secrets or private datasets committed; repository access ready; contracts match system baseline.

---

## Phase 03 of 12 — Bootstrap Terraform and OIDC *(Condensed Phase 1)*

**Prerequisites:** Phases 01–02; privileged Azure and AWS bootstrap identities.  
**Objective:** Make Terraform state remote and encrypted, then establish trusted automated planning and deployment.

- [x] **3.01 Create bootstrap configurations** — Provisioned HCL for keyless RBAC Azure state storage account/private `tfstate` container (versioning + 7-day soft-delete recovery) and AWS private encrypted S3 state bucket (block public access, SSE-S3, TLS-only, versioning + 30-day noncurrent expiry), with separate keys for bootstrap, identity, and application states.
- [x] **3.02 Migrate local bootstrap state** — Applied both bootstrap stacks with privileged credentials (AWS: 13 resources, Azure: 18 resources), migrated state to remote S3 and Azure Blob backends, verified locking (S3 `use_lockfile`; Azure blob lease), and removed local state files. Evidence: `docs/bootstrap-oidc.md`; state keys `bootstrap/aws/terraform.tfstate` and `bootstrap/azure/terraform.tfstate`.
- [x] **3.03 Create CI identities** — Defined Azure User-Assigned Managed Identities + Federated Credentials (`api://AzureADTokenExchange`) and AWS GitHub OIDC Provider + IAM Roles (`sts.amazonaws.com`) bound strictly to `Vildjentaar/datavault` without wildcard trust.
- [x] **3.04 Scope permissions** — Separated read-only `plan` identities (read state/resources + state locking only) from project-scoped `deploy` identities (`rg-datavault-prod-app` with ABAC-constrained RBAC delegation on Azure; `datavault-prod-*` with `datavault-prod-app-boundary` and explicit `Deny` on `iam:CreateAccessKey` on AWS).
- [x] **3.05 Handle Entra administration** — Created the separate `infra/identity/` Terraform stack scaffolding (`hashicorp/azuread`, state key `identity/azure/terraform.tfstate`) that Phase 07 uses for operator-applied SPA/API registrations, and documented the Phase 05 HTTPS redirect dependency in `README.md` and `docs/bootstrap-oidc.md`.
- [x] **3.06 Wire initial deployment workflow** — Added SHA-pinned OIDC `plan-aws` and `plan-azure` jobs (trusted internal PRs only, fork PRs excluded) in `.github/workflows/pull-request.yml` and OIDC `deploy-aws` / `deploy-azure` jobs with state concurrency locks in `.github/workflows/deploy.yml`.
- [x] **Exit Gate 03:** Terraform reads/writes remote state and locks it; OIDC plans on a trusted PR (PR #6 — AWS and Azure plan jobs passed) and applies on `main` (run `48795009061` — both deploy jobs passed) without permanent CI credentials; deploy trust rejects a non-`main` branch (run `48795666800` — AWS `AssumeRoleWithWebIdentity` denied, Azure `AADSTS700213`).

---

## Phase 04 of 12 — Provision AWS data services *(Condensed Phase 2)*

**Prerequisites:** Phase 03; AWS application stack and initial CI deploy workflow.  
**Objective:** Deploy the private data layer and demonstrate a real S3 event invoking Lambda.

- [x] **4.01 Create storage** — Terraform S3 bucket `datavault-prod-data-879145756466` in `eu-north-1` with Block Public Access `4/4`, `BucketOwnerEnforced`, SSE-S3 (`AES256`), a TLS-only bucket policy, and a 7-day lifecycle for disposable demo uploads. Anonymous GET returns `403`.
- [x] **4.02 Create DynamoDB table** — Terraform `datavault-prod-datasets` with `owner_id` partition key and `dataset_id` sort key, `PROVISIONED` 1 RCU / 1 WCU, and SSE enabled. Access is by owner partition key or item key with conditional updates (never `Scan`).
- [x] **4.03 Implement Lambda profiler** — `functions/dataset_profiler/profiler.py` parses UTF-8/UTF-8-BOM with `csv.reader(strict=True)`, rejects empty/malformed/duplicate-header/ragged CSVs, enforces 5 MiB / 100 columns / 100,000 rows, and returns row/column counts, per-column missing counts/percentages, and byte size without logging cell contents.
- [x] **4.04 Connect event and persistence** — `handler.py` is packaged reproducibly via `archive_file` with LF-normalized sources and `source_code_hash`; Lambda uses 256 MB / 30 s, a 7-day log group, and IAM scoped to `uploads/*` reads, table `UpdateItem`, and its own logs. `aws_lambda_permission` precedes the `ObjectCreated:*` notification filtered to `uploads/` + `.csv`.
- [x] **4.05 Handle asynchronous correctness** — The handler URL-decodes keys, processes every record, and updates only an existing `PENDING` item (`attribute_exists(dataset_id) AND #status = :pending`); permanent CSV errors become `FAILED`, while transient errors raise for retry. A duplicate event left `READY` unchanged, and a late event after deletion did not recreate the item.
- [x] **4.06 Provision runtime authorization** — Created `datavault-prod-app-api` with the app permissions boundary and an inline policy limited to `uploads/*` object operations plus table `GetItem`/`Query`/`PutItem`/`UpdateItem`/`DeleteItem`; no console password and no access key (`aws iam list-access-keys` is empty, and state contains no key material).
- [x] **4.07 Capture Phase 04 evidence** — PR #8/#9 OIDC plans passed; `main` deploy runs `48800521441` and `48802079704` succeeded for both clouds. Live synthetic verification: valid CSV → `READY` (3 rows, 3 columns, age 33.33%, department 0%, gpa 33.33%, 50 bytes); malformed CSV → `FAILED` ("Inconsistent CSV row width detected."); duplicate event kept `updated_at` unchanged; anonymous GET `403`.
- [x] **Exit Gate 04:** PR plan and `main` deployment succeed; bucket is private; DynamoDB stores metadata/profile; a real S3 upload (not manual invocation) triggered Lambda; valid CSV produced `READY` with correct statistics; malformed CSV produced `FAILED`; duplicate and post-delete events did not corrupt or recreate records; no persistent credentials exist; Phase 03 bootstrap/OIDC remains intact.

---

## Phase 05 of 12 — Provision Azure application services *(Condensed Phase 2)*

**Prerequisites:** Phase 03, AWS outputs from Phase 04; approved regions and service permissions.  
**Objective:** Deploy a low-cost frontend/API hosting layer with managed identity and a real secret vault.

- [x] **5.01 Provision hosting** — Terraform static website storage `stdatavaultwebca7926` (index/404 `index.html`; placeholder at `https://stdatavaultwebca7926.z1.web.core.windows.net/` returns HTTPS `200`), separate private Functions storage `stdatavaultfnca7926` with `function-deployment`, and Flex Consumption `datavault-prod-api-ca7926` on FC1 Linux: Python `3.12`, `512` MB, max `1` instance, **zero always-ready** blocks. `swedencentral` Python support was confirmed with `az functionapp list-flexconsumption-runtimes`.
- [x] **5.02 Configure keyless storage access** — User-assigned identity `id-datavault-prod-functions` (principal `82fe3261-f08c-41f3-81bb-470795e99439`) has `Storage Blob Data Owner`, `Storage Queue Data Contributor`, and `Storage Table Data Contributor` on the Functions storage account. Shared keys are disabled and `AzureWebJobsStorage` is identity-based; no storage keys or connection strings are in app settings or GitHub.
- [x] **5.03 Create Key Vault** — `kv-datavault-ca7926` uses Azure RBAC, `7`-day soft delete, no purge protection, and public network access (private endpoints are out of scope). Function identity has `Key Vault Secrets User`; the operator holds `Key Vault Secrets Officer` (assigned locally because the CI deploy identity is ABAC-limited to `Key Vault Secrets User`).
- [x] **5.04 Insert AWS runtime credential safely** — One access key for `datavault-prod-app-api` was inserted as Key Vault secret `aws-runtime-credentials` through the Azure SDK over stdin (no argv, file, log, or terminal output). A PowerShell UTF-8 BOM was normalized in place after the first read failed. No credential material exists in Terraform state or GitHub secrets; IAM reports one active key.
- [x] **5.05 Configure app and deploy** — Nonsecret settings only: `KEY_VAULT_URI`, `AWS_RUNTIME_SECRET_NAME`, `AWS_REGION=eu-north-1`, `DATAVAULT_S3_BUCKET=datavault-prod-data-879145756466`, `DATAVAULT_TABLE_NAME=datavault-prod-datasets`, `AZURE_CLIENT_ID`. HTTPS-only/TLS 1.2, no Application Insights. The OIDC workflow vendors Python dependencies into `.python_packages/lib/site-packages`, deploys the package, uploads the static placeholder, and runs smoke tests.
- [x] **5.06 Publish endpoint outputs** — Exported website URL, Function hostname, vault name/URI, Function identity principal, storage names, and deployment container. `GET /api/health` returns `200`; `GET /api/health?deep=1` returns `{"checks":{"keyVault":"ok","aws":"ok"}}` via managed identity and an owner-scoped DynamoDB query.
- [x] **Exit Gate 05:** Both cloud PR plans pass (PRs #11–#13) and `main` deploy run `48814226474` succeeded for AWS and Azure via OIDC. Static website serves HTTPS `200`; the deployed Python health endpoint executes; the Function App retrieves the AWS credential from Key Vault through managed identity and the live DynamoDB query succeeds. No AWS runtime credential appears in source, state, GitHub secrets, or logs; Phase 03/04 stacks remain intact; post-deploy plans report no drift. A read-only custom Web-config role was added to the plan identity so Terraform can refresh Function App settings.

---

## Phase 06 of 12 — Implement the Azure backend *(Condensed Phase 3)*

**Prerequisites:** Phases 04–05; data contracts and Key Vault access established.  
**Objective:** Implement a small REST API with robust storage operations and a testable authentication boundary.

- [x] **6.01 Create service modules** — Python Functions v2 app split into `function_app.py` (HTTP handlers), `config.py`, `identity.py`, `errors.py`, `serialization.py`, `services/aws.py` and `services/datasets.py`. Settings come from environment variables; AWS credentials reuse the Phase 05 Key Vault path with a bounded in-memory cache for managed-identity reads.
- [x] **6.02 Implement upload (`POST /api/datasets`)** — Multipart CSV upload enforces 5 MiB, 100 columns and 100,000 rows, sanitizes the filename, generates a UUID, and writes the `PENDING` DynamoDB item **before** `PutObject` to `uploads/{owner_id}/{dataset_id}.csv`. Upload failure conditionally marks the item `FAILED` only while `PENDING`, so Lambda results are never overwritten; success returns `202 {dataset_id, status}`.
- [x] **6.03 Implement retrieval (`GET /api/datasets` & `GET /api/datasets/{id}`)** — List uses an owner `Query` (never `Scan`) with `limit`/`next_token` pagination; detail uses an owner-scoped consistent read and returns `404` for missing or foreign records. DynamoDB `Decimal` values are converted to JSON numbers.
- [x] **6.04 Implement download and delete** — Download verifies ownership and object availability, then returns a 60-second presigned GET URL without logging it. Delete conditionally sets `DELETING` (blocking Lambda updates), deletes the S3 object, then conditionally deletes the DynamoDB record; partial failures leave `DELETING` for a safe retry and repeated requests return `404` once gone.
- [x] **6.05 Define API error handling** — Sanitized JSON errors for `400`, `401`, `403` (reserved for Phase 07 scope checks), `404`, `413`, `503`, plus a generic `500`; stack traces and AWS error text are never returned. Responses are bounded to dataset metadata/profile.
- [x] **6.06 Test and integrate** — 35 unit tests cover upload ordering, limits, owner isolation, pagination, presigned expiry, deletion retries, AWS failures and Decimal JSON. The authorized local harness (`tests/integration/phase06_backend_harness.py`) uses an in-process test `Identity` and Azure CLI credential (no production bypass) and passed against real AWS: valid CSV → S3 event → `READY` profile → byte-equal download → delete; malformed CSV → `FAILED` → delete. All deployed dataset routes return `401` until Phase 07 token validation.
- [x] **Exit Gate 06:** All five dataset endpoints exist and the health endpoint remains functional. Uploads create `PENDING` before S3; real S3 events invoke Lambda; the backend returns `READY`/`FAILED`; owner-scoped retrieval, download and deletion work; downloaded bytes match. Live unauthenticated calls return `401`, unit and live integration tests pass, PR #15 plans and deploy run `48825923918` succeeded, both stacks show no drift, and no credentials are exposed. Public authenticated access is deliberately deferred to Phase 07 and is not claimed here.

---

## Phase 07 of 12 — Integrate Microsoft Entra ID *(Condensed Phase 4)*

**Prerequisites:** Phase 05 hosting origin; Phase 06 API boundary; tenant authorization.  
**Objective:** Require a real Microsoft sign-in and verify access tokens at every protected backend endpoint.

- [x] **7.01 Register API in Terraform** — The operator-applied identity stack creates single-tenant `datavault-api` (client `297c449a-23d0-4a92-a2f0-9297a17e246c`) with v2 access tokens, identifier URI `api://297c449a-23d0-4a92-a2f0-9297a17e246c`, delegated `access_as_user`, a service principal, and **no client secret**.
- [x] **7.02 Register SPA in Terraform** — `datavault-spa` (client `e6aafbb2-c2e3-4093-83ad-840200ad5723`) has SPA redirect URIs `https://stdatavaultwebca7926.z1.web.core.windows.net/` and `http://localhost:5173/`, delegated API access to `access_as_user`, API preauthorization, and **no client secret**.
- [x] **7.03 Implement token validation** — `identity.py` uses PyJWT with tenant OIDC discovery and a cached JWKS client (300 s). It requires RS256, validates signature, issuer, tenant (`tid`), audience (API client ID), `exp`/`nbf`, `access_as_user` scope and `oid`, and rejects unsigned tokens, ID tokens (no `scp`), other audiences/tenants/issuers, and expired tokens.
- [x] **7.04 Enforce authorization** — `owner_id` is constructed only as `tid:oid`; all five dataset routes use the central validator. Missing/invalid tokens return `401`, a valid token without the scope returns `403`, and foreign-owner lookups return `404`. CORS allows only the exact static website origin plus `http://localhost:5173`, including preflight, without bypassing auth on data operations.
- [x] **7.05 Integrate minimal browser login** — The deployed React/MSAL interface (`frontend/src/auth.ts`) uses authorization code + PKCE popup flow for sign-in, silent-or-popup API token acquisition, an authenticated `GET /api/datasets`, and sign-out. Only public `VITE_*` configuration is used; tokens are never rendered or logged.
- [x] **7.06 Exercise security tests** — 48 Python tests cover valid, missing, expired, bad-signature, wrong-audience, wrong-tenant, wrong-issuer, missing-scope, missing-oid and unsigned tokens, plus the existing dataset and owner-isolation suites. Live verification with the signed-in Entra user's token completed upload → READY profile → list → byte-equal download → delete, with unauthenticated access returning `401`. Live cross-user isolation is **not verified**: only one permitted Entra account is available; foreign-owner `404` behavior remains unit-tested.
- [x] **Exit Gate 07:** Both registrations exist and are Terraform-managed with remote state. A genuine user access token was accepted and executed the full dataset workflow; invalid/missing tokens are rejected by unit tests (and live unauthenticated calls return `401`). Ownership derives only from `tid:oid`. No client secrets, tokens, or AWS credentials are exposed. PR #17 plans and deploy run `48836133249` succeeded, existing suites pass, and both stacks show no drift. Live two-user isolation is blocked by the single-account tenant and is reported, not claimed.

---

## Phase 08 of 12 — Build the browser interface *(Condensed Phase 4)*

**Prerequisites:** Phases 06–07; authenticated API ready.  
**Objective:** Deliver a usable three-view application and an observable asynchronous upload workflow.

- [x] **8.01 Set up React SPA** — Extended the Vite + TypeScript + MSAL app with hash routing (`#/`, `#/datasets/{id}`), centralized public configuration, and static-host-compatible navigation.
- [x] **8.02 Implement login view** — Microsoft sign-in/sign-out with auth loading and error states; silent token acquisition first with interactive fallback; the dashboard renders only after an account is established.
- [x] **8.03 Implement dataset dashboard** — CSV picker with a 5 MiB check, upload button locked while in flight (no ambiguous retry), paginated list (filename, size, upload date, status), detail navigation, download/delete actions, loading/empty/error states and sign-out.
- [x] **8.04 Implement detail view** — Filename/size/status, row and column counts, column names and missing percentages; polls every 3 s for up to 60 s while `PENDING`, stops on `READY`/`FAILED`/navigation/sign-out, offers manual refresh after the limit, and shows sanitized failure messages.
- [x] **8.05 Implement download and delete** — Requests a fresh 60-second presigned URL for each download action, confirms before deletion, refreshes the list afterward, and handles partial or failed operations without exposing credentials or CSV contents.
- [x] **8.06 Build and deploy** — `npm run lint`, `npm run typecheck`, 9 Vitest tests and the production build pass; the OIDC workflow deployed `frontend/dist` to the existing static website (`index-CQnLAr7H.js`, `index-CFUOGhuo.css`). Interactive browser screenshots/sign-in are **not** captured because this environment has no interactive browser session.
- [ ] **Exit Gate 08 (blocked on interactive browser verification):** Production frontend is deployed over HTTPS and the auth-gated UI loads; CORS preflight and unauthenticated `401` are verified; frontend/backend checks, OIDC deploys and drift plans pass; no credentials are exposed. Interactive Entra sign-in, browser upload/detail/download/delete, malformed-upload presentation and sign-out have **not** been verified in a real browser; they require a local operator with a permitted Entra account.

---

## Phase 09 of 12 — Configure Google Analytics 4 *(Condensed Phase 4)*

**Prerequisites:** Phase 08 browser deployment and a Google account with Analytics access.  
**Objective:** Track a meaningful custom event and verify it in the actual GA4 Realtime view.

- [ ] **9.01 Create GA4 property** *(Operator action required: Google Analytics access is unavailable in the agent environment. Create a GA4 property "DataVault" with a web stream for `https://stdatavaultwebca7926.z1.web.core.windows.net/`, then set GitHub variable `VITE_GA_MEASUREMENT_ID` to the resulting `G-...` ID and redeploy. Documented as a manual exception to Terraform management.)*
- [x] **9.02 Install Google tag** — Added a minimal `gtag.js` utility gated by a valid `VITE_GA_MEASUREMENT_ID` and stored consent; initializes with `send_page_view: false` so hash-routed detail URLs (which contain dataset IDs) are not sent as page views.
- [x] **9.03 Implement custom event** — Emits `dataset_uploaded` exactly once after `POST /api/datasets` returns `202`, with only `{ file_type: "csv", size_bucket: "small" | "medium" }` (small ≤ 1 MiB, medium ≤ 5 MiB). Rejections, polling, refreshes and re-renders emit nothing.
- [x] **9.04 Handle consent and resilience** — A local consent banner (no third-party CMP) loads analytics only after explicit consent; declining keeps it disabled. Analytics errors are caught and cannot affect authentication, dataset operations or error handling.
- [ ] **9.05 Verify and record evidence** *(Blocked: requires a GA4 property plus an interactive browser session and a permitted Entra account. Automated event tests and deployment are not substitutes for GA4 Realtime evidence.)*
- [x] **9.06 Document operational check** — README records GA4 property/stream creation, the `VITE_GA_MEASUREMENT_ID` public variable, enhanced-measurement privacy settings, Realtime verification steps and the manual Terraform exception.
- [ ] **Exit Gate 09 (blocked on external GA4/browser access):** Frontend integration, consent, non-identifying event parameters, automated tests, deployment and OIDC checks pass. GA4 property/stream configuration and actual Realtime observation remain outstanding operator actions; no Realtime success is claimed.

---

## Phase 10 of 12 — Complete and demonstrate CI/CD *(Condensed Phase 5)*

**Prerequisites:** Phase 03 pipeline skeleton; all application and infrastructure code available.  
**Objective:** Provide secure, reproducible GitHub Actions planning and deployment for both clouds.

- [x] **10.01 Harden PR workflow (`.github/workflows/pull-request.yml`)** — Audit confirms trusted same-repo PRs run Gitleaks, Python lint/format/tests, frontend lint/typecheck/tests/build, Terraform fmt/validate across all stacks, and remote AWS/Azure plans with state-lock permissions. Fork PRs keep local checks but are excluded from cloud plan jobs (`head.repo.full_name == github.repository`).
- [x] **10.02 Harden main workflow (`.github/workflows/deploy.yml`)** — Audit confirms push to `main` uses fresh OIDC sessions, SHA-pinned actions, concurrency locks, AWS plan/apply then Azure plan/apply, vendored Function package deployment, React production build with `VITE_GA_MEASUREMENT_ID`, static upload, and smoke tests.
- [x] **10.03 Protect deployment permissions** — Cloud jobs use `contents: read` + `id-token: write` only; AWS/Azure deploy trust remains bound to the immutable repository subject on `main` or the `production` environment; no static cloud credentials or stored GitHub secrets exist. Plan identity stays read-only, including the Phase 05 custom Web-config role limited to `Microsoft.Web/sites/config/read` and `list/action` on `rg-datavault-prod-app`. Remote state is private, encrypted and versioned. Negative OIDC test: run `48795666800`.
- [x] **10.04 Implement smoke tests** — The deploy smoke test now verifies static website `200`, API health `200`, and unauthenticated dataset access `401` with bounded cold-start retries (PRs #23/#24; successful run `48871024502`). Authenticated E2E remains operator-driven with no stored credentials.
- [x] **10.05 Document rollback & manual destroy** — README documents PR/merge deployment, frontend redeploy after GA4, revert-and-redeploy rollback, and reviewed manual destroy. Exactly two workflows remain; there is no destroy pipeline.
- [x] **10.06 Produce graded evidence** — README records representative PR, main deploy, AWS data-layer and negative OIDC runs. Current AWS, Azure and identity plans report **no changes**; the deployed inventory matches Terraform state.
- [x] **Exit Gate 10:** PR workflows run automated checks and both Terraform plans; main deploys to AWS and Azure using OIDC; packaging/deployment is reproducible from committed lockfiles; remote state is operational and protected; credentials remain out of GitHub/source/logs; representative runs are documented; no drift exists. Outstanding Phase 08/09 operator-dependent browser, GA4 Realtime and cross-user checks remain recorded there and are not simulated.

---

## Phase 11 of 12 — Run system and rubric verification *(Condensed Phase 6)*

**Prerequisites:** Phases 01–10; live environment and demo accounts.  
**Objective:** Confirm that every mandatory criterion is demonstrably working and collect evidence before submission.

- [ ] **11.01 Run happy-path test** — In an incognito browser sign in as user A; upload minimum test fixture (`age,department,gpa`); observe `PENDING` then `READY`; verify S3 object, Lambda CloudWatch log, and DynamoDB record; download file and compare bytes to original; delete dataset and verify DynamoDB record + S3 object removal.
- [ ] **11.02 Run negative & security cases** — Test expired/invalid token, wrong audience, missing scope, user B accessing user A's data, oversized CSV, malformed CSV, duplicate S3 event, and deleted-record race; verify S3 anonymous GET fails and Key Vault rejects unauthorized identity; scan source and full Git history for secret patterns.
- [ ] **11.03 Validate operational behavior** — Confirm real S3 event trigger (not manual Lambda invocation), status/error handling, cloud logs, cold start, polling timeout, and GA4 Realtime custom event; verify no raw CSV contents, secrets, or tokens appear in logs or analytics.
- [ ] **11.04 Audit IaC and CI** — Run `terraform plan` for each stack, verify remote state and locks, compare live cloud inventory against Terraform state (documenting any unmanaged resources with reasons), and confirm latest PR/main runs used OIDC without leaking credential data.
- [ ] **11.05 Review cost and limits** — Inspect Azure Cost Management and AWS Billing/Cost Explorer or Free Tier dashboard, budget status, credit usage, and projected charges; reduce log retention or idle resources if needed; record gross and credit-adjusted costs. Treat the original USD 0.05–1.60/month estimate as unverified and obtain account-specific estimates plus actuals.
- [ ] **11.06 Document & rehearse recording** — Complete `docs/test-results.md` and `docs/requirements-matrix.md` (with redacted screenshots); verify instructor access to repo and video destination; rehearse demo following the mandatory criteria checklist without exposing keys, tokens, sensitive IDs, user records, or private state.
- [ ] **Exit Gate 11:** Every mandatory requirement has a passing real-environment test and evidence; no unresolved critical/high security defects; actual cost and credits remain within course limits.

---

## Phase 12 of 12 — Submit, record and tear down *(Condensed Phase 6)*

**Prerequisites:** Phase 11 passed; final repository and running system available.  
**Objective:** Submit a verifiable repository and a maximum ten-minute demo, then remove resources safely.

- [ ] **12.01 Finalize README** — Include purpose, architecture diagram, cloud mapping and rationale, deployed components, deployment/bootstrap commands, configuration, test procedure, cost estimate and actual cost screenshots, manual-resource exceptions, known limitations, member contributions, and video link.
- [ ] **12.02 Record the demo (≤ 10 minutes)** — Follow the condensed-plan pacing:
  - `0:00–1:00` — Architecture overview (1 min)
  - `1:00–5:00` — Workflow: Entra sign-in, CSV upload/list/detail/download/delete, DynamoDB `PENDING`→`READY`, S3-triggered Lambda, GA4 Realtime (4 min)
  - `5:00–9:00` — Terraform, remote state/locking, PR plan + main deploy with OIDC, Key Vault metadata (4 min)
  - `9:00–9:45` — Actual costs and budget alerts (45 sec)
- [ ] **12.03 Review and publish video** — Check duration (≤10 min), legibility, audio, and coverage of every criterion; ensure terminal credential output, JWTs, full keys, sensitive account IDs, and private state are hidden; upload as unlisted/shareable and test link in a signed-out browser (or with instructor permissions).
- [ ] **12.04 Capture final evidence & submit** — Save redacted cost screenshots and test evidence; note deployment commit SHA and recording date; update `README.md` video link and contribution table; verify final commit and instructor repository access; submit per course platform instructions.
- [ ] **12.05 Destroy application resources** — After recording: disable automatic deployment to prevent recreation; revoke AWS runtime IAM access key, delete Key Vault secret per retention policy, empty app S3 objects/versions and static/deployment blobs as needed, then review and destroy Azure app stack and AWS app stack; remove Entra registrations if dedicated and no longer needed.
- [ ] **12.06 Clean bootstrap last** — Inspect cloud inventories and residual costs/logs; preserve evidence and migrate state to protected local storage if needed before deleting remote backend; delete remaining project state storage and OIDC roles with privileged identity after app cleanup; keep budget alerts until final billing settles and follow soft-delete/retention rules.
- [ ] **Exit Gate 12:** Instructor can access repository and ≤10-minute video covering all mandatory criteria; application resources are destroyed; remaining exceptions are justified; final cost/credit usage is verified.

---

## Mandatory Criteria Traceability Checklist

| Criterion | Implementation and Proof | Phases | Done |
| :--- | :--- | :--- | :---: |
| **Multi-cloud** | Browser → Azure API → AWS S3/DynamoDB; upload and profile complete across both clouds | 04–08 | [ ] |
| **Web interface** | Hosted React SPA; real browser dashboard, upload, detail, and delete | 08 | [ ] |
| **Backend** | Azure Functions HTTP API with authenticated requests; status codes and logs | 06–07 | [ ] |
| **Database** | DynamoDB persistent owner-scoped metadata; item shown after upload | 04, 06 | [ ] |
| **Serverless event** | S3 `ObjectCreated` notification invokes Lambda; log and `READY` update from real upload | 04, 11 | [ ] |
| **Private object storage** | S3 block public access, anonymous access denied; signed download | 04, 06 | [ ] |
| **Secrets** | Key Vault secret metadata, managed identity access, source/history scan; no value revealed | 05, 11 | [ ] |
| **Authentication** | Entra login, API access-token validation, failed unauthorized request | 07 | [ ] |
| **GA4** | `dataset_uploaded` event visible in Realtime after successful upload | 09 | [ ] |
| **Terraform + remote state** | Both stacks, bootstrap, state backends, plan output, documented exceptions | 03–05, 11 | [ ] |
| **GitHub Actions + OIDC** | PR checks and both plans; merge-to-main deploy for both providers; OIDC logs | 10 | [ ] |
| **Cost controls** | Budgets before resources, estimate, actual screenshots, credits, and teardown | 01, 11–12 | [ ] |
| **Submission** | Repository access, README, member contributions, video ≤10 minutes | 12 | [ ] |

### Minimum Live-Demo Test Dataset Fixture

```csv
age,department,gpa
20,CS,3.2
21,Math,
,CS,3.7
```

- **Expected profile:** `3` data rows, `3` columns, `age` missing = `33.33%`, `department` missing = `0%`, `gpa` missing = `33.33%`.
- **Verification:** Compare downloaded file bytes to the original fixture, then delete and confirm absence in both DynamoDB and S3.
