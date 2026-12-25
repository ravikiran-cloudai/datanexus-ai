variable "function_name" {
  description = "Lambda function name"
  type        = string
}

variable "description" {
  description = "Lambda function description"
  type        = string
  default     = ""
}

variable "role_arn" {
  description = "Lambda execution IAM role ARN"
  type        = string
}

variable "handler" {
  description = "Python handler entry point"
  type        = string
  default     = "lambda_function.lambda_handler"
}

variable "runtime" {
  description = "Lambda Python runtime"
  type        = string
  default     = "python3.12"
}

variable "artifact" {
  description = "S3 deployment package configuration"

  type = object({
    bucket     = string
    key        = string
    version_id = optional(string)
  })
}

variable "memory_size" {
  description = "Lambda memory in MB"
  type        = number
  default     = 256
}

variable "timeout" {
  description = "Lambda timeout in seconds"
  type        = number
  default     = 60
}

variable "log_retention_days" {
  description = "CloudWatch log retention"
  type        = number
  default     = 7
}

variable "environment_variables" {
  description = "Non-secret application configuration"
  type        = map(string)
  default     = {}
}

variable "tags" {
  description = "AWS resource tags"
  type        = map(string)
  default     = {}
}