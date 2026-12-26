variable "topic_name" {
  description = "Name of the SNS topic"
  type        = string
}

variable "display_name" {
  description = "Sender name shown in alert emails"
  type        = string
  default     = null
}

variable "alert_email" {
  description = "Email address that receives the alerts"
  type        = string
  sensitive   = true
}

variable "tags" {
  description = "Resource tags"
  type        = map(string)
  default     = {}
}
