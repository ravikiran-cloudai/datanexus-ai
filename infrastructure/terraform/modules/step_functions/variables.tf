variable "state_machine_name" {
  description = "Name of the Step Functions state machine"
  type        = string
}

variable "role_arn" {
  description = "Step Functions execution role ARN"
  type        = string
}

variable "workflow_file" {
  description = "Amazon States Language workflow template filename"
  type        = string
}

variable "workflow_variables" {
  description = "Variables used to render the ASL workflow template"
  type        = map(string)
  default     = {}
}

variable "log_retention_days" {
  description = "CloudWatch log retention period"
  type        = number
  default     = 7
}

variable "tags" {
  description = "Resource tags"
  type        = map(string)
  default     = {}
}

variable "environment" {
  description = "Environment"
  type        = string
  default     = "dev"
}

