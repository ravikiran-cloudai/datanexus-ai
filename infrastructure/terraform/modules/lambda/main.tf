resource "aws_cloudwatch_log_group" "this" {
  count = var.create_log_group ? 1 : 0

  name              = "/aws/lambda/${var.function_name}"
  retention_in_days = var.log_retention_days
}

resource "aws_lambda_function" "this" {
  function_name = var.function_name
  description   = var.description

  role         = var.execution_role_arn
  package_type = var.package_type

  # ZIP deployment configuration
  s3_bucket         = var.package_type == "Zip" ? var.s3_bucket : null
  s3_key            = var.package_type == "Zip" ? var.s3_key : null
  s3_object_version = var.package_type == "Zip" ? var.s3_object_version : null
  runtime           = var.package_type == "Zip" ? var.runtime : null
  handler           = var.package_type == "Zip" ? var.handler : null

  # Container image deployment configuration
  image_uri = var.package_type == "Image" ? var.image_uri : null

  memory_size   = var.memory_size
  timeout       = var.timeout
  architectures = [var.architecture]

  ephemeral_storage {
    size = var.ephemeral_storage_size
  }

  dynamic "environment" {
    for_each = length(var.environment_variables) > 0 ? [1] : []

    content {
      variables = var.environment_variables
    }
  }

  lifecycle {
    precondition {
      condition = (
        var.package_type == "Zip"
        ? var.s3_bucket != null && var.s3_key != null
        : var.image_uri != null
      )
      error_message = "Zip needs s3_bucket and s3_key. Image needs image_uri."
    }
  }

  depends_on = [aws_cloudwatch_log_group.this]
}
