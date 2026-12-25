variable "function_name" {
  description = "Name of the Lambda function"
  type        = string
}

variable "description" {
  description = "Description of the Lambda function"
  type        = string
  default     = ""
}

variable "execution_role_arn" {
  description = "IAM execution role ARN"
  type        = string
}

variable "runtime" {
  description = "Lambda runtime"
  type        = string
  default     = "python3.11"
}

variable "handler" {
  description = "Lambda function entry point"
  type        = string
  default     = "lambda_function.lambda_handler"
}

variable "s3_bucket" {
  description = "Lambda deployment artifacts bucket"
  type        = string
}

variable "s3_key" {
  description = "S3 object key of the deployment package"
  type        = string
}

variable "s3_object_version" {
  description = "Optional S3 deployment object version"
  type        = string
  default     = null
}

variable "memory_size" {
  description = "Lambda memory allocation in MB"
  type        = number
  default     = 256
}

variable "timeout" {
  description = "Lambda execution timeout in seconds"
  type        = number
  default     = 60
}

variable "architecture" {
  description = "Lambda CPU architecture"
  type        = string
  default     = "x86_64"
}

variable "environment_variables" {
  description = "Non-secret Lambda environment variables"
  type        = map(string)
  default     = {}
}

variable "create_log_group" {
  description = "Whether to create the CloudWatch log group"
  type        = bool
  default     = true
}

variable "log_retention_days" {
  description = "CloudWatch log retention in days"
  type        = number
  default     = 7
}