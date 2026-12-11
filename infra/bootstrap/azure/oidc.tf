locals {
  github_repo_full = "${var.github_owner}/${var.github_repo}"

  # GitHub emits immutable IDs in the OIDC `sub` claim for repositories created
  # after the immutable-identifier rollout, e.g.
  #   repo:owner@1234567/repo@8901234:ref:refs/heads/main
  github_subject_prefix = "repo:${var.github_owner}@${var.github_owner_id}/${var.github_repo}@${var.github_repo_id}"
  github_issuer         = "https://token.actions.githubusercontent.com"
  azure_audience        = ["api://AzureADTokenExchange"]

  # Built-in data-plane/service Role Definition GUIDs that the Deploy identity is allowed
  # to delegate inside rg-datavault-prod-app (prevents Owner/Contributor escalation):
  # - ba92f5b4-2d11-453d-a403-e96b0029c9fe : Storage Blob Data Contributor
  # - b7e6dc6d-f1e8-4753-8033-0f276bb0955b : Storage Blob Data Owner
  # - 974c5e8b-45b9-4653-ba55-5f855dd0fb88 : Storage Queue Data Contributor
  # - 0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3 : Storage Table Data Contributor
  # - 17d1049b-9a84-46fb-8f53-869881c3d3ab : Storage Account Contributor
  # - 4633458b-17de-408a-b874-0445c86b69e6 : Key Vault Secrets User
  # - 3913510d-42f4-4e42-8a64-420c390055eb : Monitoring Metrics Publisher
  delegatable_role_guids = "ba92f5b4-2d11-453d-a403-e96b0029c9fe, b7e6dc6d-f1e8-4753-8033-0f276bb0955b, 974c5e8b-45b9-4653-ba55-5f855dd0fb88, 0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3, 17d1049b-9a84-46fb-8f53-869881c3d3ab, 4633458b-17de-408a-b874-0445c86b69e6, 3913510d-42f4-4e42-8a64-420c390055eb"
}

# ---------------------------------------------------------------------------
# 1. Read-Only Plan Workload Identity (trusted internal PRs + drift checks)
# ---------------------------------------------------------------------------
resource "azurerm_user_assigned_identity" "github_plan" {
  name                = "id-${local.name_prefix}-github-plan"
  location            = azurerm_resource_group.tfstate.location
  resource_group_name = azurerm_resource_group.tfstate.name
  tags                = local.common_tags
}

resource "azurerm_federated_identity_credential" "github_plan_pr" {
  name                = "fed-${local.name_prefix}-plan-pr"
  resource_group_name = azurerm_resource_group.tfstate.name
  parent_id           = azurerm_user_assigned_identity.github_plan.id
  audience            = local.azure_audience
  issuer              = local.github_issuer
  subject             = "${local.github_subject_prefix}:pull_request"
}

resource "azurerm_federated_identity_credential" "github_plan_main" {
  name                = "fed-${local.name_prefix}-plan-main"
  resource_group_name = azurerm_resource_group.tfstate.name
  parent_id           = azurerm_user_assigned_identity.github_plan.id
  audience            = local.azure_audience
  issuer              = local.github_issuer
  subject             = "${local.github_subject_prefix}:ref:refs/heads/main"
}

resource "azurerm_role_assignment" "github_plan_app_reader" {
  scope                = azurerm_resource_group.app.id
  role_definition_name = "Reader"
  principal_id         = azurerm_user_assigned_identity.github_plan.principal_id
}

resource "azurerm_role_assignment" "github_plan_tfstate_account_reader" {
  scope                = azurerm_storage_account.tfstate.id
  role_definition_name = "Reader"
  principal_id         = azurerm_user_assigned_identity.github_plan.principal_id
}

# Azure Blob Lease locking during `terraform plan` requires Blob Data Contributor on the state container.
resource "azurerm_role_assignment" "github_plan_tfstate_container" {
  scope                = azurerm_storage_container.tfstate.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.github_plan.principal_id
}

# Function App app-settings refresh needs `config/list/action`, which the built-in Reader role lacks.
# Keep the plan identity read-only by granting only the required Web configuration reads.
resource "azurerm_role_definition" "github_plan_web_config_reader" {
  name        = "DataVault GitHub Plan Web Config Reader"
  scope       = azurerm_resource_group.app.id
  description = "Read-only Function App configuration access required by Terraform plan refresh."

  permissions {
    actions = [
      "Microsoft.Web/sites/config/read",
      "Microsoft.Web/sites/config/list/action",
    ]
    not_actions = []
  }

  assignable_scopes = [azurerm_resource_group.app.id]
}

resource "azurerm_role_assignment" "github_plan_web_config_reader" {
  scope              = azurerm_resource_group.app.id
  role_definition_id = azurerm_role_definition.github_plan_web_config_reader.role_definition_resource_id
  principal_id       = azurerm_user_assigned_identity.github_plan.principal_id
}

# ---------------------------------------------------------------------------
# 2. Project-Scoped Deploy Workload Identity (strictly main or production env)
# ---------------------------------------------------------------------------
resource "azurerm_user_assigned_identity" "github_deploy" {
  name                = "id-${local.name_prefix}-github-deploy"
  location            = azurerm_resource_group.tfstate.location
  resource_group_name = azurerm_resource_group.tfstate.name
  tags                = local.common_tags
}

resource "azurerm_federated_identity_credential" "github_deploy_main" {
  name                = "fed-${local.name_prefix}-deploy-main"
  resource_group_name = azurerm_resource_group.tfstate.name
  parent_id           = azurerm_user_assigned_identity.github_deploy.id
  audience            = local.azure_audience
  issuer              = local.github_issuer
  subject             = "${local.github_subject_prefix}:ref:refs/heads/main"
}

resource "azurerm_federated_identity_credential" "github_deploy_production_env" {
  name                = "fed-${local.name_prefix}-deploy-production"
  resource_group_name = azurerm_resource_group.tfstate.name
  parent_id           = azurerm_user_assigned_identity.github_deploy.id
  audience            = local.azure_audience
  issuer              = local.github_issuer
  subject             = "${local.github_subject_prefix}:environment:production"
}

resource "azurerm_role_assignment" "github_deploy_app_contributor" {
  scope                = azurerm_resource_group.app.id
  role_definition_name = "Contributor"
  principal_id         = azurerm_user_assigned_identity.github_deploy.principal_id
}

resource "azurerm_role_assignment" "github_deploy_app_rbac_constrained" {
  scope                = azurerm_resource_group.app.id
  role_definition_name = "Role Based Access Control Administrator"
  principal_id         = azurerm_user_assigned_identity.github_deploy.principal_id
  condition_version    = "2.0"
  condition            = <<-EOT
    (
      (
        !(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})
      )
      OR
      (
        @Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${local.delegatable_role_guids}}
      )
    )
    AND
    (
      (
        !(ActionMatches{'Microsoft.Authorization/roleAssignments/delete'})
      )
      OR
      (
        @Resource[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${local.delegatable_role_guids}}
      )
    )
  EOT
}

resource "azurerm_role_assignment" "github_deploy_tfstate_account_reader" {
  scope                = azurerm_storage_account.tfstate.id
  role_definition_name = "Reader"
  principal_id         = azurerm_user_assigned_identity.github_deploy.principal_id
}

resource "azurerm_role_assignment" "github_deploy_tfstate_container" {
  scope                = azurerm_storage_container.tfstate.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.github_deploy.principal_id
}
