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

variable "subscription_id" {
  description = "Target Azure Subscription UUID (falls back to ARM_SUBSCRIPTION_ID when null)."
  type        = string
  default     = null
}

variable "azure_location" {
  description = "Primary Azure region (must support Azure Functions Flex Consumption for Python)."
  type        = string
  default     = "swedencentral"
}

variable "manage_budget" {
  description = "Set true to create or manage the Azure subscription budget in Terraform (set false if already created in Azure Portal and not yet imported)."
  type        = bool
  default     = false
}

variable "monthly_budget_amount" {
  description = "Monthly Azure budget threshold in subscription billing currency (USD 5 or equivalent)."
  type        = number
  default     = 5
}

variable "budget_start_date" {
  description = "First day of the month when the budget begins (RFC3339 UTC: YYYY-MM-01T00:00:00Z)."
  type        = string
  default     = "2026-12-01T00:00:00Z"
}

variable "alert_emails" {
  description = "Email addresses subscribed to Azure budget notifications (required when manage_budget = true)."
  type        = list(string)
  default     = []
}

variable "enable_forecast_alert" {
  description = "Enable 100% forecasted cost notification where supported by the subscription offer."
  type        = bool
  default     = true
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

variable "github_repo" {
  description = "Exact GitHub repository name trusted for OIDC federation (wildcards prohibited)."
  type        = string
  default     = "datavault"

  validation {
    condition     = length(trimspace(var.github_repo)) > 0 && !strcontains(var.github_repo, "*")
    error_message = "github_repo must be an exact non-empty repository name without wildcards."
  }
}
