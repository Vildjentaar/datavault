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
  default     = "eu-central-1"
}

variable "monthly_budget_usd" {
  description = "Monthly AWS cost budget threshold in USD (Phase 01 guardrail: 5 USD)."
  type        = string
  default     = "5.0"
}

variable "alert_emails" {
  description = "Email addresses subscribed to AWS budget threshold notifications."
  type        = list(string)

  validation {
    condition     = length(var.alert_emails) > 0
    error_message = "At least one alert email address must be provided."
  }
}

variable "enable_forecast_alert" {
  description = "Enable 100% forecasted cost notification (disable on brand-new AWS accounts lacking ~5 weeks of billing history)."
  type        = bool
  default     = false
}
