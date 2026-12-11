data "aws_caller_identity" "current" {}

locals {
  name_prefix          = "${var.project_name}-${var.environment}"
  account_id           = data.aws_caller_identity.current.account_id
  uploads_bucket_name  = "${local.name_prefix}-data-${local.account_id}"
  dataset_table_name   = "${local.name_prefix}-datasets"
  lambda_function_name = "${local.name_prefix}-dataset-profiler"
  api_user_name        = "${local.name_prefix}-app-api"
  log_retention_days   = 7
  csv_retention_days   = 7
}
