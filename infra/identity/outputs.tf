output "tenant_id" {
  description = "Microsoft Entra Tenant ID."
  value       = data.azuread_client_config.current.tenant_id
}

output "api_client_id" {
  description = "Application (client) ID of the DataVault API registration."
  value       = azuread_application.api.client_id
}

output "api_identifier_uri" {
  description = "Application ID URI of the DataVault API."
  value       = "api://${azuread_application.api.client_id}"
}

output "api_scope" {
  description = "Delegated scope requested by the SPA."
  value       = "api://${azuread_application.api.client_id}/access_as_user"
}

output "spa_client_id" {
  description = "Application (client) ID of the browser SPA registration."
  value       = azuread_application.spa.client_id
}

output "configured_spa_redirect_uris" {
  description = "Redirect URIs configured on the SPA registration."
  value       = var.spa_redirect_uris
}
