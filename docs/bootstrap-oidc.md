# Phase 03 — Terraform Remote State & GitHub OIDC Runbook

This document defines the remote state layout, OIDC trust boundaries, least-privilege CI role separation, and operator bootstrap/migration procedure for DataVault.

---

## 1. Remote State Isolation & Locking (`3.01`, `3.02`)

| Cloud | State Backend Resource | Security & Recovery Controls | Locking Mechanism | State Keys |
| :--- | :--- | :--- | :--- | :--- |
| **AWS (`eu-north-1`)** | S3 Bucket `datavault-prod-tfstate-<account_id>` | Block Public Access (`4/4`), `BucketOwnerEnforced`, `SSE-S3` (`AES256`), TLS-only bucket policy, Versioning enabled + `30-day` noncurrent version expiry | S3 native lockfile (`use_lockfile = true` → `*.tflock`) | `bootstrap/aws/terraform.tfstate`<br>`app/aws/terraform.tfstate` |
| **Azure (`swedencentral`)** | Storage Account `stdatavaulttf<sub_hash>` (`rg-datavault-prod-tfstate`), private container `tfstate` | `shared_access_key_enabled = false`, Entra RBAC (`use_azuread_auth = true`), `TLS1_2`, HTTPS-only, Versioning + `7-day` blob & container soft-delete | Azure Blob Lease | `bootstrap/azure/terraform.tfstate`<br>`identity/azure/terraform.tfstate`<br>`app/azure/terraform.tfstate` |

---

## 2. OIDC Trust & Plan vs. Deploy Permission Matrix (`3.03`, `3.04`)

No static cloud credentials or client secrets are stored in GitHub. All cloud authentication uses short-lived GitHub Actions OIDC JWTs from `https://token.actions.githubusercontent.com` without wildcards.

| Identity | Cloud Principal | Audience (`aud`) | Permitted `sub` Claims | Granted Scope & Boundaries |
| :--- | :--- | :--- | :--- | :--- |
| **AWS Plan** | IAM Role `datavault-prod-github-plan` | `sts.amazonaws.com` | `repo:Vildjentaar@179637825/datavault@1492598056:pull_request`<br>`repo:Vildjentaar@179637825/datavault@1492598056:ref:refs/heads/main` | Read `app/aws/terraform.tfstate`; read/write/delete `app/aws/terraform.tfstate.tflock` only; read-only metadata on `datavault-prod-*` S3, DynamoDB, Lambda, Logs, and IAM (no `s3:GetObject` on user `uploads/*`, no resource writes). |
| **AWS Deploy** | IAM Role `datavault-prod-github-deploy` | `sts.amazonaws.com` | `repo:Vildjentaar@179637825/datavault@1492598056:ref:refs/heads/main`<br>`repo:Vildjentaar@179637825/datavault@1492598056:environment:production` | Read/write/lock `app/aws/*` state only (cannot access `bootstrap/aws/*`); manage `datavault-prod-data-*` S3, `datavault-prod-*` DynamoDB/Lambda/Logs; create `datavault-prod-app-*` IAM roles/users **only** when `datavault-prod-app-boundary` is attached; explicit `Deny` on `iam:CreateAccessKey` and boundary removal. |
| **Azure Plan** | Managed Identity `id-datavault-prod-github-plan` | `api://AzureADTokenExchange` | `repo:Vildjentaar@179637825/datavault@1492598056:pull_request`<br>`repo:Vildjentaar@179637825/datavault@1492598056:ref:refs/heads/main` | `Reader` on `rg-datavault-prod-app` and state storage account; `Storage Blob Data Contributor` on `tfstate` container (required to acquire/release Azure Blob Lease during `terraform plan`; zero write access to `rg-datavault-prod-app`). |
| **Azure Deploy** | Managed Identity `id-datavault-prod-github-deploy` | `api://AzureADTokenExchange` | `repo:Vildjentaar@179637825/datavault@1492598056:ref:refs/heads/main`<br>`repo:Vildjentaar@179637825/datavault@1492598056:environment:production` | `Contributor` on `rg-datavault-prod-app` only; `Role Based Access Control Administrator` on `rg-datavault-prod-app` constrained by **Azure ABAC v2.0** to data-plane roles only (`Storage Blob/Queue/Table Data *`, `Storage Account Contributor`, `Key Vault Secrets User`, `Monitoring Metrics Publisher`); `Storage Blob Data Contributor` on `tfstate` container. |

> **Immutable OIDC subjects:** GitHub now emits immutable owner/repository IDs in the `sub` claim (`repo:OWNER@OWNER_ID/REPO@REPO_ID:...`). Both bootstrap stacks expose `github_owner_id` and `github_repo_id` (defaults `179637825` and `1492598056` for this repository). Update these values before applying if the repository is transferred or recreated.

### Entra Administration Isolation (`3.05`)
- Microsoft Graph application registrations (Phase 07 API & SPA registrations) live in the dedicated [infra/identity/](../infra/identity/) stack (`hashicorp/azuread`) using remote state key `identity/azure/terraform.tfstate`.
- CI deploy identities are **not** granted Microsoft Graph directory/application write permissions. An authorized operator applies `infra/identity/` and updates `spa_redirect_uris` after Phase 05 provisions the Azure static website HTTPS origin.

---

## 3. Operator Bootstrap & State Migration Procedure (`3.02`, `3.06`)

### Budget State Import (Optional)

Phase 01 created the USD 5 budget alerts directly in each provider portal. Both bootstrap stacks default `manage_budget = false`, so applying them never deletes, duplicates, or overwrites those portal budgets. To bring an existing budget under Terraform management, set `manage_budget = true` and at least one `alert_emails` value in the stack's local `terraform.tfvars`, then import it **before** the first apply:

```powershell
# Azure (count index [0] is required because the resource uses count)
terraform -chdir=infra/bootstrap/azure import 'azurerm_consumption_budget_subscription.monthly_cost[0]' '/subscriptions/<SUBSCRIPTION_ID>/providers/Microsoft.Consumption/budgets/<PORTAL_BUDGET_NAME>'

# AWS (count index [0] is required because the resource uses count)
terraform -chdir=infra/bootstrap/aws import 'aws_budgets_budget.monthly_cost[0]' '<AWS_ACCOUNT_ID>:<PORTAL_BUDGET_NAME>'
```

Otherwise keep `manage_budget = false`; the portal budgets remain active and untouched.

### A. Bootstrap AWS & Migrate Local State (Local PowerShell)

```powershell
# 1. Initialize and apply AWS bootstrap locally using your non-root IAM bootstrap profile
terraform -chdir=infra/bootstrap/aws init
terraform -chdir=infra/bootstrap/aws apply

# 2. Capture nonsecret outputs
$AWS_STATE_BUCKET = terraform -chdir=infra/bootstrap/aws output -raw tfstate_bucket_name
$AWS_PLAN_ROLE    = terraform -chdir=infra/bootstrap/aws output -raw github_plan_role_arn
$AWS_DEPLOY_ROLE  = terraform -chdir=infra/bootstrap/aws output -raw github_deploy_role_arn
$AWS_BOUNDARY_ARN = terraform -chdir=infra/bootstrap/aws output -raw app_permissions_boundary_arn

# 3. Enable remote S3 backend with native lockfile and migrate local state
@"
bucket       = "$AWS_STATE_BUCKET"
key          = "bootstrap/aws/terraform.tfstate"
region       = "eu-north-1"
encrypt      = true
use_lockfile = true
"@ | Set-Content -Encoding UTF8 infra/bootstrap/aws/backend.hcl

Copy-Item infra/bootstrap/aws/backend.tf.migrate infra/bootstrap/aws/backend.tf -Force
terraform -chdir=infra/bootstrap/aws init -migrate-state -backend-config=backend.hcl

# 4. Verify remote state & remove local state copies
terraform -chdir=infra/bootstrap/aws state list
Remove-Item -Force -ErrorAction SilentlyContinue infra/bootstrap/aws/terraform.tfstate, infra/bootstrap/aws/terraform.tfstate.backup
```

### B. Bootstrap Azure & Migrate Local State (Azure Cloud Shell — Bash)

Open **Azure Cloud Shell** (`https://shell.azure.com`) in your signed-in Azure Portal session:

```bash
# 1. Clone your repo (or pull latest Phase 03 branch) inside Cloud Shell
git clone https://github.com/Vildjentaar/datavault.git
cd datavault
git checkout main

# 2. Export active subscription ID for Terraform azurerm v4
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)

# 3. Apply Azure bootstrap locally in Cloud Shell
terraform -chdir=infra/bootstrap/azure init
terraform -chdir=infra/bootstrap/azure apply

# 4. Capture nonsecret outputs
AZ_TENANT_ID=$(terraform -chdir=infra/bootstrap/azure output -raw tenant_id)
AZ_SUB_ID=$(terraform -chdir=infra/bootstrap/azure output -raw subscription_id)
AZ_STATE_RG=$(terraform -chdir=infra/bootstrap/azure output -raw tfstate_resource_group_name)
AZ_STATE_SA=$(terraform -chdir=infra/bootstrap/azure output -raw tfstate_storage_account_name)
AZ_PLAN_ID=$(terraform -chdir=infra/bootstrap/azure output -raw github_plan_client_id)
AZ_DEPLOY_ID=$(terraform -chdir=infra/bootstrap/azure output -raw github_deploy_client_id)

# 5. Enable RBAC remote backend and migrate local bootstrap state
cat <<EOF > infra/bootstrap/azure/backend.hcl
resource_group_name  = "${AZ_STATE_RG}"
storage_account_name = "${AZ_STATE_SA}"
container_name       = "tfstate"
key                  = "bootstrap/azure/terraform.tfstate"
use_azuread_auth     = true
EOF

cp infra/bootstrap/azure/backend.tf.migrate infra/bootstrap/azure/backend.tf
terraform -chdir=infra/bootstrap/azure init -migrate-state -backend-config=backend.hcl

# 6. Verify remote state & remove local state copies in Cloud Shell
terraform -chdir=infra/bootstrap/azure state list
rm -f infra/bootstrap/azure/terraform.tfstate infra/bootstrap/azure/terraform.tfstate.backup

# Print nonsecret values to configure GitHub repository variables
printf "\nAZURE_TENANT_ID=%s\nAZURE_SUBSCRIPTION_ID=%s\nAZURE_TFSTATE_STORAGE_ACCOUNT=%s\nAZURE_OIDC_PLAN_CLIENT_ID=%s\nAZURE_OIDC_DEPLOY_CLIENT_ID=%s\n" \
  "$AZ_TENANT_ID" "$AZ_SUB_ID" "$AZ_STATE_SA" "$AZ_PLAN_ID" "$AZ_DEPLOY_ID"
```

### C. Set Nonsecret GitHub Repository Variables (`3.06`)

Run in local PowerShell (using values printed from Steps A & B — all are public/nonsecret identifiers, **no GitHub Secrets required**):

```powershell
# AWS OIDC & Remote State Variables
gh variable set AWS_REGION --body "eu-north-1"
gh variable set AWS_TFSTATE_BUCKET --body "$AWS_STATE_BUCKET"
gh variable set AWS_OIDC_PLAN_ROLE_ARN --body "$AWS_PLAN_ROLE"
gh variable set AWS_OIDC_DEPLOY_ROLE_ARN --body "$AWS_DEPLOY_ROLE"
gh variable set AWS_APP_PERMISSIONS_BOUNDARY_ARN --body "$AWS_BOUNDARY_ARN"

# Azure OIDC & Remote State Variables
gh variable set AZURE_LOCATION --body "swedencentral"
gh variable set AZURE_TENANT_ID --body "<AZURE_TENANT_ID>"
gh variable set AZURE_SUBSCRIPTION_ID --body "<AZURE_SUBSCRIPTION_ID>"
gh variable set AZURE_TFSTATE_RESOURCE_GROUP --body "rg-datavault-prod-tfstate"
gh variable set AZURE_TFSTATE_STORAGE_ACCOUNT --body "<AZURE_TFSTATE_STORAGE_ACCOUNT>"
gh variable set AZURE_TFSTATE_CONTAINER --body "tfstate"
gh variable set AZURE_APP_RESOURCE_GROUP --body "rg-datavault-prod-app"
gh variable set AZURE_OIDC_PLAN_CLIENT_ID --body "<AZURE_OIDC_PLAN_CLIENT_ID>"
gh variable set AZURE_OIDC_DEPLOY_CLIENT_ID --body "<AZURE_OIDC_DEPLOY_CLIENT_ID>"
```

Once those variables are set:
- Every trusted internal Pull Request automatically executes **`AWS Remote Terraform Plan (OIDC)`** and **`Azure Remote Terraform Plan (OIDC)`** in [.github/workflows/pull-request.yml](../.github/workflows/pull-request.yml).
- Every merge/push to `main` (or manual `workflow_dispatch`) executes **`Deploy AWS Stack via OIDC`** and **`Deploy Azure Stack via OIDC`** in [.github/workflows/deploy.yml](../.github/workflows/deploy.yml).

### D. Verify OIDC and Close Exit Gate 03

```powershell
# 1. Confirm all nonsecret repository variables are present
gh variable list --repo Vildjentaar/datavault

# 2. Trigger the main OIDC deployment and watch it
gh workflow run deploy.yml --repo Vildjentaar/datavault
gh run list --repo Vildjentaar/datavault --workflow deploy.yml --limit 3
gh run watch --repo Vildjentaar/datavault

# 3. Confirm both remote state locations exist and no local state remains
aws s3 ls "s3://$AWS_STATE_BUCKET/bootstrap/aws/"
aws s3 ls "s3://$AWS_STATE_BUCKET/app/aws/"
az storage blob list --account-name "$AZ_STATE_SA" --container-name tfstate \
  --auth-mode login -o table
Get-ChildItem -Recurse -Force -Filter "*.tfstate*" infra
```

Then:
- Open a small trusted internal PR (for example the Phase 04 branch) and confirm both **`AWS Remote Terraform Plan (OIDC)`** and **`Azure Remote Terraform Plan (OIDC)`** run and succeed.
- Confirm a fork PR does not receive cloud access (plan jobs are gated on a same-repository head and the OIDC trust subjects are repository-specific).
- Save the redacted evidence listed in [docs/evidence/README.md](./evidence/README.md), then tick **`3.02`** and **Exit Gate 03** in [TASKS.md](../TASKS.md).

