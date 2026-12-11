# Redacted Evidence Directory

Store redacted verification screenshots and sanitized operational evidence in this folder.

## Redaction Checklist (Before Saving Any Image or Log)
- Mask **Subscription IDs**, **AWS Account IDs**, **Billing Account Numbers**, and **personal email addresses**.
- Never include **access keys**, **client secrets**, **JWTs**, **presigned S3 URLs**, or **Terraform state outputs containing sensitive metadata**.

## Expected Phase 01 Evidence (`1.03`, `1.07`)
- `phase01-azure-budget-redacted.png` — Azure Cost Management USD 5/month budget & alert status
- `phase01-aws-budget-redacted.png` — AWS Billing and Cost Management USD 5/month budget & alert status
