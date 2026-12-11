# Reproducible zero-dependency package: standard-library profiler plus the S3 handler.
data "archive_file" "lambda" {
  type        = "zip"
  output_path = "${path.module}/dataset_profiler.zip"

  source {
    filename = "profiler.py"
    content  = replace(file("${path.module}/../../functions/dataset_profiler/profiler.py"), "\r\n", "\n")
  }

  source {
    filename = "handler.py"
    content  = replace(file("${path.module}/../../functions/dataset_profiler/handler.py"), "\r\n", "\n")
  }
}

resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${local.lambda_function_name}"
  retention_in_days = local.log_retention_days
}

resource "aws_lambda_function" "profiler" {
  function_name    = local.lambda_function_name
  description      = "Profiles uploaded DataVault CSVs and updates DynamoDB PENDING records."
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  handler          = "handler.lambda_handler"
  filename         = data.archive_file.lambda.output_path
  source_code_hash = data.archive_file.lambda.output_base64sha256
  memory_size      = 256
  timeout          = 30

  environment {
    variables = {
      DATAVAULT_TABLE_NAME = aws_dynamodb_table.datasets.name
    }
  }

  depends_on = [aws_cloudwatch_log_group.lambda]

  tags = {
    Name = local.lambda_function_name
  }
}

resource "aws_lambda_permission" "allow_s3" {
  statement_id  = "AllowS3ObjectCreated"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.profiler.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.uploads.arn
}

resource "aws_s3_bucket_notification" "uploads" {
  bucket = aws_s3_bucket.uploads.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.profiler.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "uploads/"
    filter_suffix       = ".csv"
  }

  depends_on = [aws_lambda_permission.allow_s3]
}
