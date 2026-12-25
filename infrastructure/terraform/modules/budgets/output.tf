output "budget_name" {
  description = "Name of the created AWS budget"
  value       = aws_budgets_budget.monthly.name
}

output "budget_limit_usd" {
  description = "Configured monthly budget"
  value       = var.monthly_budget_usd
}