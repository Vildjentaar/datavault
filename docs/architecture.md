# DataVault Architecture Baseline

## Service Boundaries

DataVault separates the **Azure application layer** from the **AWS data & event layer** so both clouds are mutually necessary:

```text
Browser (React SPA on Azure Storage $web)
  ├── Sign-in / Access Token ──► Microsoft Entra ID (Auth Code + PKCE)
  ├── Custom Event ────────────► Google Analytics 4 (dataset_uploaded)
  └── Authenticated API Calls ─► Azure Functions Python API (JWT validation)
                                   ├── Secret Retrieval ──► Azure Key Vault (Managed Identity)
                                   ├── Metadata CRUD ─────► AWS DynamoDB (owner_id, dataset_id)
                                   └── Object Put/Delete/Presigned GET ──► AWS Private S3
                                                                             │
                                                                 ObjectCreated:*.csv
                                                                             ▼
                                                                   AWS Lambda CSV Profiler
                                                                             │
                                                                 Conditional Update (PENDING -> READY/FAILED)
                                                                             ▼
                                                                        AWS DynamoDB
```

CI/CD runs via **GitHub Actions with OIDC** (no static cloud access keys stored in GitHub) to plan and deploy Terraform stacks and application artifacts.

## Resource Ownership by Terraform Stack

| Stack | Path | Managed Resources |
| :--- | :--- | :--- |
| **AWS Bootstrap** | `infra/bootstrap/aws/` | Account budget, encrypted S3 state bucket, GitHub OIDC provider, plan/deploy IAM roles |
| **Azure Bootstrap** | `infra/bootstrap/azure/` | Account budget, private state storage container, Entra workload identities/federated credentials, scoped RBAC |
| **Identity (if separated)** | `infra/identity/` *(if needed)* | Microsoft Entra API & SPA app registrations when Graph permissions require privileged operator run |
| **AWS Application** | `infra/aws/` | Private S3 bucket (SSE-S3, TLS-only, lifecycle), DynamoDB table, Lambda function, CloudWatch log group, Lambda IAM role & S3 invoke permission, S3 notification, restricted runtime IAM user/policy |
| **Azure Application** | `infra/azure/` | Static website storage account, private Functions host/deployment storage, Flex Consumption plan & Python Function App, user-assigned managed identity, Key Vault, Application Insights, CORS, RBAC |

## Security & Cost Principles

- **No static cloud credentials in GitHub or Terraform state:** CI uses OIDC; runtime AWS key pair is issued manually in Phase 05 directly into Azure Key Vault in process memory only.
- **No direct browser access to AWS DynamoDB or AWS credentials:** Browser downloads via short-lived (`~60s`) S3 presigned GET URLs issued after Entra JWT validation and ownership check.
- **Budget discipline:** USD 5 monthly alerts per account before application provisioning; total project cost target `< USD 30`.
