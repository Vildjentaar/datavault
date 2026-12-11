output "azure_location" {
  description = "Configured primary Azure region."
  value       = var.azure_location
}

output "budget_id" {
  description = "Resource ID of the Azure subscription monthly budget."
  value       = azurerm_consumption_budget_subscription.monthly_cost.id
}
