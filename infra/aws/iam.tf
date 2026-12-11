# Lambda execution role: S3 read on uploads, DynamoDB conditional update, bounded logs.
data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    sid     = "LambdaServiceAssumeRole"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account_id]
    }
  }
}

resource "aws_iam_role" "lambda" {
  name                 = "${local.name_prefix}-app-lambda"
  description          = "Execution role for the DataVault CSV profiling Lambda."
  assume_role_policy   = data.aws_iam_policy_document.lambda_assume_role.json
  permissions_boundary = var.permissions_boundary_arn

  tags = {
    Name = "${local.name_prefix}-app-lambda"
  }

  lifecycle {
    precondition {
      condition     = var.permissions_boundary_arn != null && can(regex("^arn:aws:iam::[0-9]{12}:policy/.+$", var.permissions_boundary_arn))
      error_message = "permissions_boundary_arn must be the AWS application permissions boundary ARN exported by infra/bootstrap/aws."
    }
  }
}

data "aws_iam_policy_document" "lambda_permissions" {
  statement {
    sid       = "ReadUploadedCsvObjects"
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.uploads.arn}/uploads/*"]
  }

  statement {
    sid       = "UpdateDatasetRecords"
    effect    = "Allow"
    actions   = ["dynamodb:UpdateItem"]
    resources = [aws_dynamodb_table.datasets.arn]
  }

  statement {
    sid       = "WriteLambdaLogs"
    effect    = "Allow"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.lambda.arn}:*"]
  }
}

resource "aws_iam_role_policy" "lambda" {
  name   = "${local.name_prefix}-app-lambda-policy"
  role   = aws_iam_role.lambda.id
  policy = data.aws_iam_policy_document.lambda_permissions.json
}

# Restricted runtime identity for the future Azure Functions API.
# No access key is created here; the key is issued outside Terraform in Phase 05 and stored in Key Vault.
resource "aws_iam_user" "api" {
  name                 = local.api_user_name
  path                 = "/"
  permissions_boundary = var.permissions_boundary_arn

  tags = {
    Name = local.api_user_name
  }

  lifecycle {
    precondition {
      condition     = var.permissions_boundary_arn != null && can(regex("^arn:aws:iam::[0-9]{12}:policy/.+$", var.permissions_boundary_arn))
      error_message = "permissions_boundary_arn must be the AWS application permissions boundary ARN exported by infra/bootstrap/aws."
    }
  }
}

data "aws_iam_policy_document" "api" {
  statement {
    sid       = "ManageUploadedCsvObjects"
    effect    = "Allow"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${aws_s3_bucket.uploads.arn}/uploads/*"]
  }

  statement {
    sid    = "ManageDatasetMetadata"
    effect = "Allow"
    actions = [
      "dynamodb:GetItem",
      "dynamodb:Query",
      "dynamodb:PutItem",
      "dynamodb:UpdateItem",
      "dynamodb:DeleteItem",
    ]
    resources = [aws_dynamodb_table.datasets.arn]
  }
}

resource "aws_iam_user_policy" "api" {
  name   = "${local.name_prefix}-app-api-policy"
  user   = aws_iam_user.api.name
  policy = data.aws_iam_policy_document.api.json
}
