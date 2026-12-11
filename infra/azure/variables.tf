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
  description = "Primary Azure region for DataVault hosting and secret services."
  type        = string
  default     = "swedencentral"
}

variable "resource_group_name" {
  description = "Project-scoped Azure Resource Group created by infra/bootstrap/azure."
  type        = string
  default     = "rg-datavault-prod-app"
}
