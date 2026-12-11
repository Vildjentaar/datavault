# Redacted Evidence Directory

Store redacted verification screenshots and sanitized operational evidence in this folder.

## Redaction Checklist (Before Saving Any Image or Log)
- Mask **Subscription IDs**, **AWS Account IDs**, **Billing Account Numbers**, and **personal email addresses**.
- Never include **access keys**, **client secrets**, **JWTs**, **presigned S3 URLs**, or **Terraform state outputs containing sensitive metadata**.

## Expected Phase 01 Evidence (`1.03`, `1.07`)
- `phase01-azure-budget-redacted.png` — Azure Cost Management USD 5/month budget & alert status
- `phase01-aws-budget-redacted.png` — AWS Billing and Cost Management USD 5/month budget & alert status

## Expected Phase 03 Evidence (`3.02`, `3.06`)
- `phase03-aws-remote-state-redacted.png` — AWS S3 state bucket/object and lockfile verification.
- `phase03-azure-remote-state-redacted.png` — Azure `tfstate` container/blob and lease verification.
- `phase03-pr-plan-redacted.png` — Trusted PR `plan-aws` and `plan-azure` OIDC job summaries.
- `phase03-main-deploy-redacted.png` — `main` OIDC deploy job summaries with no static credentials.
- `phase03-oidc-trust-redacted.png` — Federated identity/role trust subject scoping (no account secrets).
