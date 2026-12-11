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

variable "aws_region" {
  description = "AWS region of the Phase 04 data layer."
  type        = string
  default     = "eu-north-1"
}

variable "aws_s3_bucket_name" {
  description = "Private S3 upload bucket exported by the Phase 04 AWS stack."
  type        = string
  default     = "datavault-prod-data-879145756466"
}

variable "aws_dynamodb_table_name" {
  description = "DynamoDB dataset table exported by the Phase 04 AWS stack."
  type        = string
  default     = "datavault-prod-datasets"
}

variable "deploy_principal_id" {
  description = "Principal ID of the GitHub deploy managed identity, used to grant data-plane upload access for static and Function package deployment."
  type        = string
  default     = null
}

variable "entra_tenant_id" {
  description = "Microsoft Entra tenant that issues access tokens (defaults to the current subscription tenant)."
  type        = string
  default     = null
}

variable "entra_api_client_id" {
  description = "Application (client) ID of the datavault-api registration; empty keeps dataset routes closed."
  type        = string
  default     = ""
}
