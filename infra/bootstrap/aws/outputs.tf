output "aws_region" {
  description = "Configured primary AWS region."
  value       = var.aws_region
}

output "tfstate_bucket_name" {
  description = "Private encrypted S3 bucket storing Terraform remote state."
  value       = aws_s3_bucket.tfstate.bucket
}

output "bootstrap_state_key" {
  description = "Remote state object key for the AWS bootstrap stack."
  value       = local.bootstrap_state_key
}

output "app_state_key" {
  description = "Remote state object key for the AWS application stack."
  value       = local.app_state_key
}

output "github_oidc_provider_arn" {
  description = "ARN of the AWS IAM OIDC provider trusting GitHub Actions."
  value       = local.github_oidc_provider_arn
}

output "github_plan_role_arn" {
  description = "ARN of the read-only IAM role assumed by GitHub Actions on PR plans."
  value       = aws_iam_role.github_plan.arn
}

output "github_deploy_role_arn" {
  description = "ARN of the project-scoped IAM role assumed by GitHub Actions on main deployments."
  value       = aws_iam_role.github_deploy.arn
}

output "app_permissions_boundary_arn" {
  description = "Permissions boundary ARN required on IAM roles/users created by the AWS application stack."
  value       = aws_iam_policy.app_permissions_boundary.arn
}

output "budget_name" {
  description = "Name of the AWS monthly cost budget when managed in Terraform."
  value       = var.manage_budget ? aws_budgets_budget.monthly_cost[0].name : null
}
