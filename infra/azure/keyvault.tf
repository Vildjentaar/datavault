# Azure RBAC-authorized vault. Secret values are written by an authorized operator, never Terraform.
resource "azurerm_key_vault" "main" {
  name                          = local.key_vault_name
  location                      = var.azure_location
  resource_group_name           = data.azurerm_resource_group.app.name
  tenant_id                     = data.azurerm_client_config.current.tenant_id
  sku_name                      = "standard"
  rbac_authorization_enabled    = true
  soft_delete_retention_days    = 7
  purge_protection_enabled      = false
  public_network_access_enabled = true

  network_acls {
    default_action = "Allow"
    bypass         = "AzureServices"
  }

  tags = local.common_tags
}
