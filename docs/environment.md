# Phase 01 Environment & Readiness Evidence

> **Security Reminder:** Store only nonsecret values here. Never commit credentials, tokens, access keys, or unredacted account identifiers/receipts.

## 1. Development Machine & Tooling (`1.05`)

- **OS:** Windows (PowerShell, `CurrentUser` ExecutionPolicy = `RemoteSigned`)
- **Last Verified Date:** 2026-12-11

| Tool | Required | Installed Version | Check Command | Status |
| :--- | :--- | :--- | :--- | :--- |
| Git | Yes | `2.51.1.windows.1` | `git --version` | Verified |
| Terraform | Yes | `v1.17.2` | `terraform version` | Verified |
| Python | Yes | `3.12.10` | `python --version` | Verified |
| Node.js LTS | Yes | `v22.17.0` | `node --version` | Verified |
| npm | Yes | `10.9.2` | `npm --version` | Verified |
| Azure CLI (`az`) | Yes | `2.94.1` | `az version` | Verified |
| AWS CLI v2 (`aws`) | Yes | `aws-cli/2.43.6` | `aws --version` | Verified |
| Azure Functions Core Tools v4 (`func`) | Yes | `4.17.0` | `func --version` | Verified |
| GitHub CLI (`gh`) | Optional | `2.106.1` | `gh --version` | Verified |

---

## 2. Cloud Accounts, Plans & Selected Regions (`1.01`, `1.02`, `1.04`, `1.06`)

### Azure
- **Access Mode:** Verified via Azure Portal web session. One-time operator CLI actions (Phase 03 bootstrap, Phase 05 Key Vault secret seeding, Phase 12 teardown) run via **Azure Cloud Shell** in the portal browser; ongoing CI/CD runs via **GitHub Actions OIDC**.
- **Subscription & Tenant Status:** Active credit-backed/eligible Azure subscription verified in portal.
- **Selected Primary Region:** `swedencentral` (supports Azure Functions Flex Consumption for Python 3.12, Azure Storage static websites, Azure Key Vault RBAC, User-Assigned Managed Identity, and Application Insights; geographically close with no multi-region replication).
- **Permission Checklist:**
  - [x] Resource group creation & scoped RBAC role assignments verified
  - [x] Microsoft Entra ID application registration permissions verified
  - [x] Required services available in `swedencentral` (`Microsoft.Web`, `Microsoft.Storage`, `Microsoft.KeyVault`, `Microsoft.Insights`)

### AWS
- **Access Mode:** Verified AWS account using an MFA-enabled privileged non-root identity (root access keys are never created or used).
- **Account Plan:** Eligible AWS Free Tier / credit-backed account.
- **Selected Primary Region:** `eu-central-1` (Frankfurt — supports S3, Lambda Python 3.12, DynamoDB, IAM, CloudWatch Logs; single-region deployment with S3 and Lambda co-located to avoid cross-region data transfer).
- **Security Checklist:**
  - [x] MFA enabled on root & bootstrap identities
  - [x] Privileged non-root IAM/SSO identity used for bootstrap (no root access keys)
  - [x] Required services available in `eu-central-1` (S3, Lambda, DynamoDB, IAM, CloudWatch) + global AWS Budgets

---

## 3. Budget Alerts (`1.03`)

Budget-only Terraform bootstrap stacks are committed in:
- [infra/bootstrap/azure/](../infra/bootstrap/azure/) (`azurerm_consumption_budget_subscription`)
- [infra/bootstrap/aws/](../infra/bootstrap/aws/) (`aws_budgets_budget`)

### Current Budget Status
- [x] **Azure Monthly Budget Alert (USD 5/month):** Configured in Azure Portal.
  - *Terraform Import Note (Phase 03):* To bring the portal-created budget under Terraform management, set `manage_budget = true` and `alert_emails = ["<email>"]` in the local `terraform.tfvars`, then import it during the Phase 03 bootstrap:
    ```bash
    terraform -chdir=infra/bootstrap/azure import 'azurerm_consumption_budget_subscription.monthly_cost[0]' /subscriptions/<SUBSCRIPTION_ID>/providers/Microsoft.Consumption/budgets/<PORTAL_BUDGET_NAME>
    ```
    Leave `manage_budget = false` (the default) to keep the portal-created budget unmanaged.
- [x] **AWS Monthly Budget Alert (USD 5/month):** Configured (actual-spend alerts at `50%` and `100%`; `enable_forecast_alert = false` for new account if insufficient billing history).
  - *Terraform Import Note (Phase 03):* To manage the existing budget in Terraform, set `manage_budget = true` and `alert_emails = ["<email>"]`, then:
    ```bash
    terraform -chdir=infra/bootstrap/aws import 'aws_budgets_budget.monthly_cost[0]' <AWS_ACCOUNT_ID>:<PORTAL_BUDGET_NAME>
    ```
- [ ] **Redacted Evidence Captured:** Place redacted screenshots (account IDs, emails, and billing identifiers masked) in `docs/evidence/`:
  - `docs/evidence/phase01-azure-budget-redacted.png`
  - `docs/evidence/phase01-aws-budget-redacted.png`

---

## 4. Regional Cost Envelope & Resource Limits (`1.04`)

Target usage profile: `< 1,000` synthetic CSV uploads (max `5 MiB` each, `< 1 GB` total storage), single environment, torn down in Phase 12.

| Cloud & Service | Region | Configuration / Limit Guardrail | Estimated Monthly Gross Cost (Before Credits/Free Tier) |
| :--- | :--- | :--- | :--- |
| **Azure Storage (Static Site + Functions Host + TF State)** | `swedencentral` | Standard LRS (`3` small containers/accounts), no GRS replication | `~$0.05 – $0.35` |
| **Azure Functions (Flex Consumption, Python 3.12)** | `swedencentral` | Always-ready instances = `0`, low max instance cap, free grant (`250k` executions) | `$0.00` (within free grant) |
| **Azure Key Vault (Standard)** | `swedencentral` | `1` secret (`aws-runtime-credentials`), cached in Function process memory, no Private Endpoint | `< $0.05` |
| **Application Insights / Log Analytics** | `swedencentral` | Bounded logging + daily ingestion cap (`<= 5 GB/month` free allowance) | `$0.00` |
| **AWS S3 (Private Data Bucket + TF State Bucket)** | `eu-central-1` | SSE-S3, short demo object lifecycle expiry, single region | `~$0.02 – $0.10` |
| **AWS DynamoDB** | `eu-central-1` | Standard table class, `1 RCU / 1 WCU` provisioned (Always Free up to `25 RCU / 25 WCU` & `25 GB`) | `$0.00` (within Free Tier) |
| **AWS Lambda + CloudWatch Logs** | `eu-central-1` | Python 3.12, bounded memory/timeout, short (`7-day`) log retention (`1M` reqs + `5 GB` logs Free Tier) | `$0.00` (within Free Tier) |
| **Cross-Cloud Data Transfer (Azure ↔ AWS)** | `swedencentral` ↔ `eu-central-1` | `< 1 GB` demo traffic (`100 GB/month` outbound free tier allowance) | `$0.00 – $0.15` |
| **AWS & Azure Budgets** | Global | `1` monthly cost budget per cloud (`50%` & `100%` thresholds) | `$0.00` |
| **Total Estimated Envelope** | | **Hard Alert: USD 5/account · Course Cap: USD 30 total** | **`~$0.07 – $0.65 / month` (`$0.00` net with credits)** |
