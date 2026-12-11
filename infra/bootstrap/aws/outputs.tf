output "aws_region" {
  description = "Configured primary AWS region."
  value       = var.aws_region
}

output "budget_name" {
  description = "Name of the AWS monthly cost budget."
  value       = aws_budgets_budget.monthly_cost.name
}
