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

variable "bronze_verify_artifact_key" {
  description = "Versioned S3 object key of the Bronze verification Lambda"
  type        = string

  validation {
    condition = (
      startswith(var.bronze_verify_artifact_key, "lambda/bronze-verify/") &&
      endswith(var.bronze_verify_artifact_key, "/function.zip")
    )

    error_message = "The artifact key must reference a Bronze verification Lambda ZIP."
  }
}

variable "silver_process_image_digest" {
  description = "Digest of the Silver Lambda image in ECR"
  type        = string

  validation {
    condition     = can(regex("^sha256:[a-f0-9]{64}$", var.silver_process_image_digest))
    error_message = "The image digest must look like sha256: followed by 64 hex characters."
  }
}

variable "gold_process_image_digest" {
  description = "Digest of the Gold Lambda image in ECR"
  type        = string

  validation {
    condition     = can(regex("^sha256:[a-f0-9]{64}$", var.gold_process_image_digest))
    error_message = "The image digest must look like sha256: followed by 64 hex characters."
  }
}
