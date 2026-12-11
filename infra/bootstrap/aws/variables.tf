variable "project_name" {
  description = "Short project identifier used for resource naming."
  type        = string
  default     = "datavault"
}

variable "environment" {
  description = "Deployment environment label."
  type        = string
  default     = "prod"
}

variable "aws_region" {
  description = "Primary AWS region for DataVault resources."
  type        = string
  default     = "eu-north-1"
}

variable "manage_budget" {
  description = "Set true to create or manage the AWS monthly budget in Terraform (set false if already created manually in Billing Console and not yet imported)."
  type        = bool
  default     = false
}

variable "monthly_budget_usd" {
  description = "Monthly AWS cost budget threshold in USD (Phase 01 guardrail: 5 USD)."
  type        = string
  default     = "5.0"
}

variable "alert_emails" {
  description = "Email addresses subscribed to AWS budget threshold notifications (required when manage_budget = true)."
  type        = list(string)
  default     = []
}

variable "enable_forecast_alert" {
  description = "Enable 100% forecasted cost notification (disable on brand-new AWS accounts lacking ~5 weeks of billing history)."
  type        = bool
  default     = false
}

variable "github_owner" {
  description = "Exact GitHub user or organization owning the repository (wildcards prohibited)."
  type        = string
  default     = "Vildjentaar"

  validation {
    condition     = length(trimspace(var.github_owner)) > 0 && !strcontains(var.github_owner, "*")
    error_message = "github_owner must be an exact non-empty owner name without wildcards."
  }
}

variable "github_repo" {
  description = "Exact GitHub repository name trusted for OIDC federation (wildcards prohibited)."
  type        = string
  default     = "datavault"

  validation {
    condition     = length(trimspace(var.github_repo)) > 0 && !strcontains(var.github_repo, "*")
    error_message = "github_repo must be an exact non-empty repository name without wildcards."
  }
}

variable "github_owner_id" {
  description = "Immutable numeric GitHub owner ID used in OIDC subject claims (repo:owner@ID/repo@ID)."
  type        = string
  default     = "179637825"

  validation {
    condition     = can(regex("^[0-9]+$", var.github_owner_id))
    error_message = "github_owner_id must be the numeric immutable GitHub owner ID."
  }
}

variable "github_repo_id" {
  description = "Immutable numeric GitHub repository ID used in OIDC subject claims (repo:owner@ID/repo@ID)."
  type        = string
  default     = "1492598056"

  validation {
    condition     = can(regex("^[0-9]+$", var.github_repo_id))
    error_message = "github_repo_id must be the numeric immutable GitHub repository ID."
  }
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub Actions IAM OIDC provider in this AWS account (set false and provide existing_github_oidc_provider_arn if one already exists)."
  type        = bool
  default     = true
}

variable "existing_github_oidc_provider_arn" {
  description = "ARN of an existing token.actions.githubusercontent.com IAM OIDC provider when create_github_oidc_provider = false."
  type        = string
  default     = null
}
