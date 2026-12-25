variable "bucket_name" {
  description = "Globally unique S3 bucket name"
  type        = string
}

variable "data_layer" {
  description = "Medallion architecture data layer"
  type        = string

  validation {
    condition     = contains(["bronze", "silver", "gold", "artifacts"], var.data_layer)
    error_message = "Data layer must be bronze, silver, gold or artifacts."
  }
}

variable "noncurrent_retention_days" {
  description = "Retention period for noncurrent object versions"
  type        = number
  default     = 30
}