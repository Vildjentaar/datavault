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
  description = "Email addresses subscribed to Azure budget notifications."
  type        = list(string)

  validation {
    condition     = length(var.alert_emails) > 0
    error_message = "At least one alert email address must be provided."
  }
}

variable "enable_forecast_alert" {
  description = "Enable 100% forecasted cost notification where supported by the subscription offer."
  type        = bool
  default     = true
}
