output "azure_location" {
  description = "Configured primary Azure region."
  value       = var.azure_location
}

output "tenant_id" {
  description = "Azure Entra Tenant ID."
  value       = data.azurerm_client_config.current.tenant_id
}

output "subscription_id" {
  description = "Azure Subscription UUID."
  value       = data.azurerm_subscription.current.subscription_id
}

output "tfstate_resource_group_name" {
  description = "Resource group hosting the Terraform state storage account and CI identities."
  value       = azurerm_resource_group.tfstate.name
}

output "tfstate_storage_account_name" {
  description = "Keyless RBAC-protected Azure Storage Account storing Terraform remote state."
  value       = azurerm_storage_account.tfstate.name
}

output "tfstate_container_name" {
  description = "Private Blob container storing Terraform remote state blobs."
  value       = azurerm_storage_container.tfstate.name
}

output "bootstrap_state_key" {
  description = "Remote state blob key for the Azure bootstrap stack."
  value       = local.bootstrap_state_key
}

output "identity_state_key" {
  description = "Remote state blob key for the separate Entra identity stack."
  value       = local.identity_state_key
}

output "app_state_key" {
  description = "Remote state blob key for the Azure application stack."
  value       = local.app_state_key
}

output "app_resource_group_name" {
  description = "Project-scoped Resource Group where the Azure application stack deploys resources."
  value       = azurerm_resource_group.app.name
}

output "github_plan_client_id" {
  description = "Client ID of the User-Assigned Managed Identity used by GitHub Actions on PR plans."
  value       = azurerm_user_assigned_identity.github_plan.client_id
}

output "github_deploy_client_id" {
  description = "Client ID of the User-Assigned Managed Identity used by GitHub Actions on main deployments."
  value       = azurerm_user_assigned_identity.github_deploy.client_id
}

output "budget_id" {
  description = "Resource ID of the Azure subscription monthly budget when managed in Terraform."
  value       = var.manage_budget ? azurerm_consumption_budget_subscription.monthly_cost[0].id : null
}
