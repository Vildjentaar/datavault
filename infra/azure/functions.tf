resource "azurerm_user_assigned_identity" "functions" {
  name                = "id-${local.name_prefix}-functions"
  location            = var.azure_location
  resource_group_name = data.azurerm_resource_group.app.name
  tags                = local.common_tags
}

resource "azurerm_service_plan" "functions" {
  name                = "${local.name_prefix}-functions-plan"
  resource_group_name = data.azurerm_resource_group.app.name
  location            = var.azure_location
  os_type             = "Linux"
  sku_name            = "FC1"
  tags                = local.common_tags
}

resource "azurerm_function_app_flex_consumption" "api" {
  name                              = local.function_app_name
  resource_group_name               = data.azurerm_resource_group.app.name
  location                          = var.azure_location
  service_plan_id                   = azurerm_service_plan.functions.id
  runtime_name                      = "python"
  runtime_version                   = "3.12"
  maximum_instance_count            = 1
  instance_memory_in_mb             = 512
  https_only                        = true
  storage_container_type            = "blobContainer"
  storage_container_endpoint        = "${azurerm_storage_account.functions.primary_blob_endpoint}${azurerm_storage_container.deployment.name}"
  storage_authentication_type       = "UserAssignedIdentity"
  storage_user_assigned_identity_id = azurerm_user_assigned_identity.functions.id

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.functions.id]
  }

  app_settings = {
    KEY_VAULT_URI               = azurerm_key_vault.main.vault_uri
    AWS_RUNTIME_SECRET_NAME     = "aws-runtime-credentials"
    AWS_REGION                  = var.aws_region
    DATAVAULT_S3_BUCKET         = var.aws_s3_bucket_name
    DATAVAULT_TABLE_NAME        = var.aws_dynamodb_table_name
    AZURE_CLIENT_ID             = azurerm_user_assigned_identity.functions.client_id
    FUNCTIONS_WORKER_RUNTIME    = "python"
    FUNCTIONS_EXTENSION_VERSION = "~4"
  }

  site_config {
    minimum_tls_version = "1.2"
  }

  tags = local.common_tags

  depends_on = [
    azurerm_role_assignment.function_storage_blob,
    azurerm_role_assignment.function_storage_queue,
    azurerm_role_assignment.function_storage_table,
    azurerm_role_assignment.function_key_vault,
  ]
}
