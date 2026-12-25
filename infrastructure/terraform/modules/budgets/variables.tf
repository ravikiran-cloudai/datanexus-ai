variable "budget_name" {
  description = "Name of the AWS budget"
  type        = string
}

variable "aws_account_id" {
  description = "Target AWS account ID"
  type        = string
  sensitive   = true
}

variable "monthly_budget_usd" {
  description = "Monthly budget amount in USD"
  type        = number

  validation {
    condition     = var.monthly_budget_usd > 0
    error_message = "Budget must be greater than zero."
  }
}

variable "budget_alert_email" {
  description = "Email address for cost alerts"
  type        = string
  sensitive   = true
}

variable "alert_thresholds" {
  description = "Actual cost alert percentages"
  type        = set(number)
  default     = [50, 80, 100]
}

variable "forecast_threshold" {
  description = "Forecast cost alert percentage"
  type        = number
  default     = 100
}