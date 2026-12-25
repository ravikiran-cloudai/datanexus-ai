variable "role_name" {
  description = "IAM role name"
  type        = string
}

variable "role_description" {
  description = "IAM role description"
  type        = string
  default     = null
}

variable "environment" {
  description = "Deployment environment"
  type        = string

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging or prod."
  }
}

variable "trust_policy_file" {
  description = "Trust policy JSON filename"
  type        = string
}

variable "permissions_policy_file" {
  description = "Permissions policy JSON filename"
  type        = string
}

variable "aws_account_id" {
  description = "Target AWS account ID"
  type        = string
  sensitive   = true
}

variable "policy_variables" {
  description = "Extra values for placeholders in the policy files"
  type        = map(string)
  default     = {}
}

variable "extra_policy_files" {
  description = "Additional permissions policy JSON filenames, keyed by a short name"
  type        = map(string)
  default     = {}
}

variable "trust_policy_template_vars" {
  description = "Variables for the trust policy template; required if the file has placeholders"
  type        = map(string)
  default     = {}
}
