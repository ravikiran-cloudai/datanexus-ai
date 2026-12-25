resource "aws_cloudwatch_log_group" "this" {
  count = var.create_log_group ? 1 : 0

  name              = "/aws/lambda/${var.function_name}"
  retention_in_days = var.log_retention_days
}

resource "aws_lambda_function" "this" {
  function_name = var.function_name
  description   = var.description

  role    = var.execution_role_arn
  runtime = var.runtime
  handler = var.handler

  package_type = "Zip"
  s3_bucket    = var.s3_bucket
  s3_key       = var.s3_key

  s3_object_version = var.s3_object_version

  memory_size   = var.memory_size
  timeout       = var.timeout
  architectures = [var.architecture]

  dynamic "environment" {
    for_each = length(var.environment_variables) > 0 ? [1] : []

    content {
      variables = var.environment_variables
    }
  }

  depends_on = [aws_cloudwatch_log_group.this]
}