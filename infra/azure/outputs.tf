output "azure_location" {
  description = "Configured Azure region for application hosting services."
  value       = var.azure_location
}

output "static_website_storage_account_name" {
  description = "Storage account hosting the public static website."
  value       = azurerm_storage_account.web.name
}

output "static_website_url" {
  description = "HTTPS static website endpoint."
  value       = azurerm_storage_account.web.primary_web_endpoint
}

output "function_app_name" {
  description = "Flex Consumption Function App name."
  value       = azurerm_function_app_flex_consumption.api.name
}

output "function_app_hostname" {
  description = "Default HTTPS hostname of the Function App."
  value       = azurerm_function_app_flex_consumption.api.default_hostname
}

output "function_identity_principal_id" {
  description = "Principal ID of the Function App user-assigned managed identity."
  value       = azurerm_user_assigned_identity.functions.principal_id
}

output "function_storage_account_name" {
  description = "Private storage account used for Function host state and deployment."
  value       = azurerm_storage_account.functions.name
}

output "function_deployment_container_name" {
  description = "Blob container receiving Function deployment packages."
  value       = azurerm_storage_container.deployment.name
}

output "key_vault_name" {
  description = "Key Vault holding the AWS runtime credential secret."
  value       = azurerm_key_vault.main.name
}

output "key_vault_uri" {
  description = "Key Vault URI consumed by the Function App."
  value       = azurerm_key_vault.main.vault_uri
}

output "aws_runtime_secret_name" {
  description = "Key Vault secret name for the restricted AWS runtime credential."
  value       = "aws-runtime-credentials"
}
