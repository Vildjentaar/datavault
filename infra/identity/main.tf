data "azuread_client_config" "current" {}

locals {
  api_display_name = "${var.project_name}-api"
  spa_display_name = "${var.project_name}-spa"
}

# Backend API: exposes the delegated access_as_user scope and issues v2 access tokens.
resource "azuread_application" "api" {
  display_name     = local.api_display_name
  sign_in_audience = "AzureADMyOrg"

  api {
    requested_access_token_version = 2
  }

  # Managed by the dedicated identifier-uri, permission-scope and known-clients resources.
  lifecycle {
    ignore_changes = [identifier_uris, oauth2_permission_scope_ids, api]
  }
}

resource "azuread_application_identifier_uri" "api" {
  application_id = azuread_application.api.id
  identifier_uri = "api://${azuread_application.api.client_id}"
}

resource "random_uuid" "api_scope" {}

resource "azuread_application_permission_scope" "api" {
  application_id             = azuread_application.api.id
  scope_id                   = random_uuid.api_scope.result
  value                      = "access_as_user"
  type                       = "User"
  admin_consent_display_name = "Access DataVault API"
  admin_consent_description  = "Allows the application to access the DataVault API as the signed-in user."
  user_consent_display_name  = "Access DataVault API"
  user_consent_description   = "Allows the application to access the DataVault API as you."

  depends_on = [azuread_application_identifier_uri.api]
}

# Browser SPA: no client secret, authorization code + PKCE redirect URIs only.
resource "azuread_application" "spa" {
  display_name     = local.spa_display_name
  sign_in_audience = "AzureADMyOrg"

  single_page_application {
    redirect_uris = var.spa_redirect_uris
  }

  # Managed by azuread_application_api_access.
  lifecycle {
    ignore_changes = [required_resource_access]
  }
}

resource "azuread_application_api_access" "spa" {
  application_id = azuread_application.spa.id
  api_client_id  = azuread_application.api.client_id
  scope_ids      = [azuread_application_permission_scope.api.scope_id]

  depends_on = [azuread_service_principal.api]
}

resource "azuread_application_known_clients" "api" {
  application_id   = azuread_application.api.id
  known_client_ids = [azuread_application.spa.client_id]
}

resource "azuread_service_principal" "api" {
  client_id = azuread_application.api.client_id
}

resource "azuread_service_principal" "spa" {
  client_id = azuread_application.spa.client_id
}
