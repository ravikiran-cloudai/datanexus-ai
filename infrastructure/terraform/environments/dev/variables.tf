variable "aws_account_id" {
  type        = string
  description = "Authorized AWS account"
  sensitive   = true
}

variable "monthly_budget_usd" {
  description = "Monthly DEV budget in USD"
  type        = number
  default     = 20
}

variable "budget_alert_email" {
  description = "Budget notification email"
  type        = string
  sensitive   = true
}


variable "environment" {
  description = "Environment"
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project name used in resource names and tags"
  type        = string
  default     = "datanexus-ai"
}

variable "github_oidc_subject" {
  description = "Authorized GitHub Actions OIDC subject"
  type        = string
}
