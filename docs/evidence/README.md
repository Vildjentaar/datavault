# Redacted Evidence Directory

Store redacted verification screenshots and sanitized operational evidence in this folder.

## Redaction Checklist (Before Saving Any Image or Log)
- Mask **Subscription IDs**, **AWS Account IDs**, **Billing Account Numbers**, and **personal email addresses**.
- Never include **access keys**, **client secrets**, **JWTs**, **presigned S3 URLs**, or **Terraform state outputs containing sensitive metadata**.

## Expected Phase 01 Evidence (`1.03`, `1.07`) — Condensed Phase 1
- `phase01-azure-budget-redacted.png` — Azure Cost Management USD 5/month budget & alert status
- `phase01-aws-budget-redacted.png` — AWS Billing and Cost Management USD 5/month budget & alert status

## Expected Phase 03 Evidence (`3.02`, `3.06`) — Condensed Phase 1
- `phase03-aws-remote-state-redacted.png` — AWS S3 state bucket/object and lockfile verification.
- `phase03-azure-remote-state-redacted.png` — Azure `tfstate` container/blob and lease verification.
- `phase03-pr-plan-redacted.png` — Trusted PR `plan-aws` and `plan-azure` OIDC job summaries.
- `phase03-main-deploy-redacted.png` — `main` OIDC deploy job summaries with no static credentials.
- `phase03-oidc-trust-redacted.png` — Federated identity/role trust subject scoping (no account secrets).

## Expected Evidence by Condensed Phase (Revision 2.0)

### Condensed Phase 2 — Deploy AWS and Azure infrastructure (`4.xx`, `5.xx`)
- `condensed2-aws-resources-redacted.png` — private S3 bucket, DynamoDB table, Lambda, and `ObjectCreated` notification.
- `condensed2-azure-resources-redacted.png` — static website, Flex Consumption Function App, managed identity, and Key Vault.
- `condensed2-health-endpoint-redacted.png` — API health `200` and Key Vault-backed AWS connectivity check.

### Condensed Phase 3 — Implement API and event processing (`4.03`–`4.05`, `6.xx`)
- `condensed3-api-tests-redacted.png` — passing API/unit tests and owner-isolation assertions.
- `condensed3-pending-ready-redacted.png` — DynamoDB item transitioning `PENDING` → `READY` with the Lambda log.
- `condensed3-s3-to-lambda-redacted.png` — real S3 `ObjectCreated` event and Lambda invocation (not manual).

### Condensed Phase 4 — Authentication, browser UI, analytics (`7.xx`–`9.xx`)
- `condensed4-entra-login-redacted.png` — real Entra sign-in and authenticated API request.
- `condensed4-auth-negative-redacted.png` — invalid token and foreign-owner access rejected (`401`/`404`).
- `condensed4-ga4-realtime-redacted.png` — `dataset_uploaded` event visible in GA4 Realtime.

### Condensed Phase 5 — Complete GitHub Actions CI/CD (`10.xx`)
- `condensed5-pr-plan-redacted.png` — trusted-PR Terraform plans for both stacks.
- `condensed5-main-deploy-redacted.png` — OIDC main deployment, health checks, and unauthorized `401`.
- `condensed5-run-links.md` — sanitized run links and deployment commit SHA.

### Condensed Phase 6 — Demonstrate, submit, clean up (`11.xx`–`12.xx`)
- `condensed6-costs-redacted.png` — Azure/AWS actual cost, credits, and budget status.
- `condensed6-teardown-redacted.png` — application resources destroyed and residual-cost check.
- Record the ≤10-minute video link and complete `docs/requirements-matrix.md`.
