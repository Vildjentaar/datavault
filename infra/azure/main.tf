data "azurerm_client_config" "current" {}

data "azurerm_resource_group" "app" {
  name = var.resource_group_name
}

locals {
  name_prefix       = "${var.project_name}-${var.environment}"
  clean_project     = substr(replace(lower(var.project_name), "-", ""), 0, 11)
  subscription_hash = substr(sha256(data.azurerm_client_config.current.subscription_id), 0, 6)

  static_web_storage_name = "st${local.clean_project}web${local.subscription_hash}"
  function_storage_name   = "st${local.clean_project}fn${local.subscription_hash}"
  function_app_name       = "${local.name_prefix}-api-${local.subscription_hash}"
  key_vault_name          = "kv-${var.project_name}-${local.subscription_hash}"

  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
    Stack       = "app-azure"
  }
}
