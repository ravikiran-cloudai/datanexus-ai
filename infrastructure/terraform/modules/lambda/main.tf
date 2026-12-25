resource "aws_cloudwatch_log_group" "this" {
  name              = "/aws/lambda/${var.function_name}"
  retention_in_days = var.log_retention_days

  tags = var.tags
}

resource "aws_lambda_function" "this" {
  function_name = var.function_name
  description   = var.description

  role         = var.role_arn
  handler      = var.handler
  runtime      = var.runtime
  package_type = "Zip"

  s3_bucket         = var.artifact.bucket
  s3_key            = var.artifact.key
  s3_object_version = var.artifact.version_id

  memory_size   = var.memory_size
  timeout       = var.timeout
  architectures = ["x86_64"]

  environment {
    variables = var.environment_variables
  }

  tags = var.tags

  depends_on = [
    aws_cloudwatch_log_group.this
  ]
}