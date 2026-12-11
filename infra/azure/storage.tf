# Public static website account for the React SPA (placeholder in Phase 05).
resource "azurerm_storage_account" "web" {
  name                            = local.static_web_storage_name
  resource_group_name             = data.azurerm_resource_group.app.name
  location                        = var.azure_location
  account_kind                    = "StorageV2"
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  allow_nested_items_to_be_public = true
  shared_access_key_enabled       = false
  public_network_access_enabled   = true

  tags = local.common_tags
}

resource "azurerm_storage_account_static_website" "web" {
  storage_account_id = azurerm_storage_account.web.id
  index_document     = "index.html"
  error_404_document = "index.html"
}

# Private storage for the Function App host state and deployment package.
resource "azurerm_storage_account" "functions" {
  name                            = local.function_storage_name
  resource_group_name             = data.azurerm_resource_group.app.name
  location                        = var.azure_location
  account_kind                    = "StorageV2"
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  public_network_access_enabled   = true

  tags = local.common_tags
}

resource "azurerm_storage_container" "deployment" {
  name                  = "function-deployment"
  storage_account_id    = azurerm_storage_account.functions.id
  container_access_type = "private"
}
