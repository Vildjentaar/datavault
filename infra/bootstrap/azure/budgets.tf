data "azurerm_subscription" "current" {}

resource "azurerm_consumption_budget_subscription" "monthly_cost" {
  name            = "${var.project_name}-${var.environment}-monthly-budget"
  subscription_id = data.azurerm_subscription.current.id

  amount     = var.monthly_budget_amount
  time_grain = "Monthly"

  time_period {
    start_date = var.budget_start_date
  }

  notification {
    enabled        = true
    threshold      = 50.0
    operator       = "GreaterThan"
    threshold_type = "Actual"
    contact_emails = var.alert_emails
  }

  notification {
    enabled        = true
    threshold      = 100.0
    operator       = "GreaterThan"
    threshold_type = "Actual"
    contact_emails = var.alert_emails
  }

  dynamic "notification" {
    for_each = var.enable_forecast_alert ? [1] : []
    content {
      enabled        = true
      threshold      = 100.0
      operator       = "GreaterThan"
      threshold_type = "Forecasted"
      contact_emails = var.alert_emails
    }
  }
}
