output "aws_region" {
  description = "Configured AWS region for application data services."
  value       = var.aws_region
}

output "uploads_bucket_name" {
  description = "Private S3 bucket receiving CSV uploads."
  value       = aws_s3_bucket.uploads.bucket
}

output "uploads_bucket_arn" {
  description = "ARN of the private CSV upload bucket."
  value       = aws_s3_bucket.uploads.arn
}

output "dataset_table_name" {
  description = "DynamoDB table storing dataset metadata and profile results."
  value       = aws_dynamodb_table.datasets.name
}

output "dataset_table_arn" {
  description = "ARN of the dataset metadata table."
  value       = aws_dynamodb_table.datasets.arn
}

output "lambda_function_name" {
  description = "S3-triggered CSV profiler Lambda function name."
  value       = aws_lambda_function.profiler.function_name
}

output "lambda_function_arn" {
  description = "ARN of the CSV profiler Lambda function."
  value       = aws_lambda_function.profiler.arn
}

output "api_user_name" {
  description = "Restricted AWS IAM user reserved for the Azure Functions API (no access key in Terraform)."
  value       = aws_iam_user.api.name
}

output "api_user_arn" {
  description = "ARN of the restricted API runtime IAM user."
  value       = aws_iam_user.api.arn
}
