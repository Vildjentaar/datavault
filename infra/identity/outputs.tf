data "azuread_client_config" "current" {}

output "tenant_id" {
  description = "Verified Microsoft Entra Tenant ID from the operator identity stack."
  value       = data.azuread_client_config.current.tenant_id
}

output "configured_spa_redirect_uris" {
  description = "Configured SPA redirect URIs (to be bound to Entra SPA registration in Phase 07)."
  value       = var.spa_redirect_uris
}
