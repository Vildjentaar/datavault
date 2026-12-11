locals {
  github_repo_full = "${var.github_owner}/${var.github_repo}"

  # GitHub emits immutable IDs in the OIDC `sub` claim for repositories created
  # after the immutable-identifier rollout, e.g.
  #   repo:owner@1234567/repo@8901234:ref:refs/heads/main
  github_subject_prefix = "repo:${var.github_owner}@${var.github_owner_id}/${var.github_repo}@${var.github_repo_id}"
  github_oidc_provider_arn = (
    var.create_github_oidc_provider
    ? aws_iam_openid_connect_provider.github[0].arn
    : var.existing_github_oidc_provider_arn
  )
  name_prefix = "${var.project_name}-${var.environment}"
}

resource "aws_iam_openid_connect_provider" "github" {
  count = var.create_github_oidc_provider ? 1 : 0

  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]

  thumbprint_list = [
    "6938fd4d98bab03faadb97b34396831e3780aea1",
    "1c58a3a8518e8759bf075b76b750d4f2df264fcd",
  ]
}

# Permissions boundary limiting any IAM role/user created by the AWS application stack
# strictly to DataVault data-plane operations (no IAM/admin escalation).
data "aws_iam_policy_document" "app_permissions_boundary" {
  statement {
    sid    = "AllowProjectS3UploadsOnly"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:DeleteObject",
      "s3:ListBucket",
    ]
    resources = [
      "arn:aws:s3:::${local.name_prefix}-data-*",
      "arn:aws:s3:::${local.name_prefix}-data-*/uploads/*",
    ]
  }

  statement {
    sid    = "AllowProjectDynamoDBOnly"
    effect = "Allow"
    actions = [
      "dynamodb:GetItem",
      "dynamodb:Query",
      "dynamodb:PutItem",
      "dynamodb:UpdateItem",
      "dynamodb:DeleteItem",
    ]
    resources = [
      "arn:aws:dynamodb:${var.aws_region}:${local.aws_account_id}:table/${local.name_prefix}-*",
      "arn:aws:dynamodb:${var.aws_region}:${local.aws_account_id}:table/${local.name_prefix}-*/index/*",
    ]
  }

  statement {
    sid    = "AllowLambdaCloudWatchLogsOnly"
    effect = "Allow"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = [
      "arn:aws:logs:${var.aws_region}:${local.aws_account_id}:log-group:/aws/lambda/${local.name_prefix}-*:*",
    ]
  }
}

resource "aws_iam_policy" "app_permissions_boundary" {
  name        = "${local.name_prefix}-app-boundary"
  description = "Permissions boundary for IAM principals provisioned by the DataVault AWS application stack."
  policy      = data.aws_iam_policy_document.app_permissions_boundary.json
}

# ---------------------------------------------------------------------------
# 1. Read-Only Plan Role (trusted internal PRs + post-deploy drift checks)
# ---------------------------------------------------------------------------
data "aws_iam_policy_document" "github_plan_trust" {
  statement {
    sid     = "GitHubActionsPlanOIDC"
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [local.github_oidc_provider_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values = [
        "${local.github_subject_prefix}:pull_request",
        "${local.github_subject_prefix}:ref:refs/heads/main",
      ]
    }
  }
}

resource "aws_iam_role" "github_plan" {
  name               = "${local.name_prefix}-github-plan"
  description        = "Read-only Terraform planning role for GitHub Actions OIDC (state lock allowed, app writes denied)."
  assume_role_policy = data.aws_iam_policy_document.github_plan_trust.json

  lifecycle {
    precondition {
      condition     = local.github_oidc_provider_arn != null && length(trimspace(coalesce(local.github_oidc_provider_arn, ""))) > 0
      error_message = "A valid GitHub OIDC provider ARN is required."
    }
  }
}

data "aws_iam_policy_document" "github_plan_permissions" {
  statement {
    sid       = "ListAppRemoteStatePrefix"
    effect    = "Allow"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.tfstate.arn]

    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["app/aws/*", "app/aws"]
    }
  }

  statement {
    sid       = "ReadStateBucketLocation"
    effect    = "Allow"
    actions   = ["s3:GetBucketLocation"]
    resources = [aws_s3_bucket.tfstate.arn]
  }

  statement {
    sid       = "ReadAppRemoteState"
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.tfstate.arn}/${local.app_state_key}"]
  }

  statement {
    sid    = "ManageAppStateLockFileOnly"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:DeleteObject",
    ]
    resources = ["${aws_s3_bucket.tfstate.arn}/${local.app_state_key}.tflock"]
  }

  statement {
    sid    = "ReadProjectS3MetadataOnly"
    effect = "Allow"
    actions = [
      "s3:GetAccelerateConfiguration",
      "s3:GetBucket*",
      "s3:GetEncryptionConfiguration",
      "s3:GetLifecycleConfiguration",
      "s3:GetObjectTagging",
      "s3:GetReplicationConfiguration",
      "s3:ListBucket",
    ]
    resources = ["arn:aws:s3:::${local.name_prefix}-data-*"]
  }

  statement {
    sid    = "ReadProjectDynamoDBAndLambdaAndLogs"
    effect = "Allow"
    actions = [
      "dynamodb:Describe*",
      "dynamodb:ListTagsOfResource",
      "lambda:Get*",
      "lambda:ListVersionsByFunction",
      "logs:DescribeLogGroups",
      "logs:ListTagsForResource",
      "logs:ListTagsLogGroup",
    ]
    resources = ["*"]
  }

  statement {
    sid    = "ReadProjectIAMPrincipals"
    effect = "Allow"
    actions = [
      "iam:GetPolicy",
      "iam:GetPolicyVersion",
      "iam:GetRole",
      "iam:GetRolePolicy",
      "iam:GetUser",
      "iam:GetUserPolicy",
      "iam:ListAttachedRolePolicies",
      "iam:ListAttachedUserPolicies",
      "iam:ListPolicyVersions",
      "iam:ListRolePolicies",
      "iam:ListUserPolicies",
    ]
    resources = [
      "arn:aws:iam::${local.aws_account_id}:role/${local.name_prefix}-app-*",
      "arn:aws:iam::${local.aws_account_id}:user/${local.name_prefix}-app-*",
      "arn:aws:iam::${local.aws_account_id}:policy/${local.name_prefix}-*",
    ]
  }
}

resource "aws_iam_role_policy" "github_plan" {
  name   = "${local.name_prefix}-github-plan-policy"
  role   = aws_iam_role.github_plan.id
  policy = data.aws_iam_policy_document.github_plan_permissions.json
}

# ---------------------------------------------------------------------------
# 2. Project-Scoped Deploy Role (strictly main branch or production env)
# ---------------------------------------------------------------------------
data "aws_iam_policy_document" "github_deploy_trust" {
  statement {
    sid     = "GitHubActionsDeployOIDC"
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [local.github_oidc_provider_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values = [
        "${local.github_subject_prefix}:ref:refs/heads/main",
        "${local.github_subject_prefix}:environment:production",
      ]
    }
  }
}

resource "aws_iam_role" "github_deploy" {
  name               = "${local.name_prefix}-github-deploy"
  description        = "Project-scoped deployment role for GitHub Actions OIDC on main."
  assume_role_policy = data.aws_iam_policy_document.github_deploy_trust.json
}

data "aws_iam_policy_document" "github_deploy_permissions" {
  statement {
    sid       = "ListAppRemoteStatePrefix"
    effect    = "Allow"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.tfstate.arn]

    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["app/aws/*", "app/aws"]
    }
  }

  statement {
    sid       = "ReadStateBucketLocation"
    effect    = "Allow"
    actions   = ["s3:GetBucketLocation"]
    resources = [aws_s3_bucket.tfstate.arn]
  }

  statement {
    sid    = "ReadWriteAppRemoteStateAndLock"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:DeleteObject",
    ]
    resources = ["${aws_s3_bucket.tfstate.arn}/app/aws/*"]
  }

  statement {
    sid       = "ManageProjectDataS3Buckets"
    effect    = "Allow"
    actions   = ["s3:*"]
    resources = ["arn:aws:s3:::${local.name_prefix}-data-*"]
  }

  statement {
    sid    = "ManageProjectDynamoDBTables"
    effect = "Allow"
    actions = [
      "dynamodb:CreateTable",
      "dynamodb:DeleteTable",
      "dynamodb:Describe*",
      "dynamodb:ListTagsOfResource",
      "dynamodb:TagResource",
      "dynamodb:UntagResource",
      "dynamodb:UpdateContinuousBackups",
      "dynamodb:UpdateTable",
      "dynamodb:UpdateTimeToLive",
    ]
    resources = [
      "arn:aws:dynamodb:${var.aws_region}:${local.aws_account_id}:table/${local.name_prefix}-*",
    ]
  }

  statement {
    sid    = "ManageProjectLambdaFunctions"
    effect = "Allow"
    actions = [
      "lambda:AddPermission",
      "lambda:CreateFunction",
      "lambda:DeleteFunction",
      "lambda:Get*",
      "lambda:ListVersionsByFunction",
      "lambda:PublishVersion",
      "lambda:RemovePermission",
      "lambda:TagResource",
      "lambda:UntagResource",
      "lambda:UpdateFunctionCode",
      "lambda:UpdateFunctionConfiguration",
    ]
    resources = [
      "arn:aws:lambda:${var.aws_region}:${local.aws_account_id}:function:${local.name_prefix}-*",
    ]
  }

  statement {
    sid       = "DescribeLogGroups"
    effect    = "Allow"
    actions   = ["logs:DescribeLogGroups"]
    resources = ["*"]
  }

  statement {
    sid    = "ManageProjectLambdaLogGroups"
    effect = "Allow"
    actions = [
      "logs:CreateLogGroup",
      "logs:DeleteLogGroup",
      "logs:DeleteRetentionPolicy",
      "logs:ListTagsForResource",
      "logs:ListTagsLogGroup",
      "logs:PutRetentionPolicy",
      "logs:TagLogGroup",
      "logs:TagResource",
      "logs:UntagLogGroup",
      "logs:UntagResource",
    ]
    resources = [
      "arn:aws:logs:${var.aws_region}:${local.aws_account_id}:log-group:/aws/lambda/${local.name_prefix}-*",
      "arn:aws:logs:${var.aws_region}:${local.aws_account_id}:log-group:/aws/lambda/${local.name_prefix}-*:*",
    ]
  }

  statement {
    sid    = "CreateBoundedAppIAMPrincipals"
    effect = "Allow"
    actions = [
      "iam:CreateRole",
      "iam:CreateUser",
      "iam:PutRolePermissionsBoundary",
      "iam:PutUserPermissionsBoundary",
    ]
    resources = [
      "arn:aws:iam::${local.aws_account_id}:role/${local.name_prefix}-app-*",
      "arn:aws:iam::${local.aws_account_id}:user/${local.name_prefix}-app-*",
    ]

    condition {
      test     = "StringEquals"
      variable = "iam:PermissionsBoundary"
      values   = [aws_iam_policy.app_permissions_boundary.arn]
    }
  }

  statement {
    sid    = "ManageAppIAMPrincipalsAndPolicies"
    effect = "Allow"
    actions = [
      "iam:AttachRolePolicy",
      "iam:AttachUserPolicy",
      "iam:CreatePolicy",
      "iam:CreatePolicyVersion",
      "iam:DeletePolicy",
      "iam:DeletePolicyVersion",
      "iam:DeleteRole",
      "iam:DeleteRolePolicy",
      "iam:DeleteUser",
      "iam:DeleteUserPolicy",
      "iam:DetachRolePolicy",
      "iam:DetachUserPolicy",
      "iam:GetPolicy",
      "iam:GetPolicyVersion",
      "iam:GetRole",
      "iam:GetRolePolicy",
      "iam:GetUser",
      "iam:GetUserPolicy",
      "iam:ListAttachedRolePolicies",
      "iam:ListAttachedUserPolicies",
      "iam:ListPolicyVersions",
      "iam:ListRolePolicies",
      "iam:ListUserPolicies",
      "iam:PutRolePolicy",
      "iam:PutUserPolicy",
      "iam:TagPolicy",
      "iam:TagRole",
      "iam:TagUser",
      "iam:UntagPolicy",
      "iam:UntagRole",
      "iam:UntagUser",
      "iam:UpdateAssumeRolePolicy",
      "iam:UpdateRole",
    ]
    resources = [
      "arn:aws:iam::${local.aws_account_id}:role/${local.name_prefix}-app-*",
      "arn:aws:iam::${local.aws_account_id}:user/${local.name_prefix}-app-*",
      "arn:aws:iam::${local.aws_account_id}:policy/${local.name_prefix}-app-*",
    ]
  }

  statement {
    sid       = "PassAppRoleToLambdaOnly"
    effect    = "Allow"
    actions   = ["iam:PassRole"]
    resources = ["arn:aws:iam::${local.aws_account_id}:role/${local.name_prefix}-app-*"]

    condition {
      test     = "StringEquals"
      variable = "iam:PassedToService"
      values   = ["lambda.amazonaws.com"]
    }
  }

  statement {
    sid    = "DenyStaticCredentialsAndBoundaryRemovalInCI"
    effect = "Deny"
    actions = [
      "iam:CreateAccessKey",
      "iam:CreateLoginProfile",
      "iam:DeleteRolePermissionsBoundary",
      "iam:DeleteUserPermissionsBoundary",
    ]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "github_deploy" {
  name   = "${local.name_prefix}-github-deploy-policy"
  role   = aws_iam_role.github_deploy.id
  policy = data.aws_iam_policy_document.github_deploy_permissions.json
}
