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
  description = "Primary AWS region for DataVault data and event services."
  type        = string
  default     = "eu-central-1"
}

variable "permissions_boundary_arn" {
  description = "IAM permissions boundary ARN exported by infra/bootstrap/aws for application IAM roles and users."
  type        = string
  default     = null
}
