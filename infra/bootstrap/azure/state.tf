data "azurerm_client_config" "current" {}

locals {
  name_prefix                  = "${var.project_name}-${var.environment}"
  clean_project                = substr(replace(lower(var.project_name), "/[^a-z0-9]/", ""), 0, 10)
  sub_hash                     = substr(sha256(data.azurerm_subscription.current.subscription_id), 0, 10)
  tfstate_storage_account_name = "st${local.clean_project}tf${local.sub_hash}"

  bootstrap_state_key = "bootstrap/azure/terraform.tfstate"
  identity_state_key  = "identity/azure/terraform.tfstate"
  app_state_key       = "app/azure/terraform.tfstate"

  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
    Stack       = "bootstrap-azure"
  }
}

resource "azurerm_resource_group" "tfstate" {
  name     = "rg-${local.name_prefix}-tfstate"
  location = var.azure_location
  tags     = local.common_tags
}

resource "azurerm_resource_group" "app" {
  name     = "rg-${local.name_prefix}-app"
  location = var.azure_location
  tags = merge(local.common_tags, {
    Stack = "app-azure"
  })
}

# Assign data-plane RBAC at the Resource Group level before provisioning the keyless
# Storage Account so RBAC propagates while the Storage Account is being created.
resource "azurerm_role_assignment" "operator_tfstate_blob_owner" {
  scope                = azurerm_resource_group.tfstate.id
  role_definition_name = "Storage Blob Data Owner"
  principal_id         = data.azurerm_client_config.current.object_id
}

resource "azurerm_storage_account" "tfstate" {
  name                            = local.tfstate_storage_account_name
  resource_group_name             = azurerm_resource_group.tfstate.name
  location                        = azurerm_resource_group.tfstate.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  tags                            = local.common_tags

  blob_properties {
    versioning_enabled = true

    delete_retention_policy {
      days = 7
    }

    container_delete_retention_policy {
      days = 7
    }
  }

  depends_on = [azurerm_role_assignment.operator_tfstate_blob_owner]
}

resource "azurerm_storage_container" "tfstate" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.tfstate.id
  container_access_type = "private"
}
