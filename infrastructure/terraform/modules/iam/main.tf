locals {
  policy_dir = "${path.module}/policies/${var.environment}"

  # Values that replace the ${...} placeholders in the policy files.
  policy_values = merge(var.policy_variables, {
    aws_account_id = var.aws_account_id
    role_name      = var.role_name
  })
}

resource "aws_iam_role" "this" {
  name        = var.role_name
  description = var.role_description

  # Trust policies with ${...} placeholders must be given trust_policy_template_vars.
  assume_role_policy = length(var.trust_policy_template_vars) > 0 ? templatefile(
    "${path.module}/policies/${var.environment}/${var.trust_policy_file}",
    var.trust_policy_template_vars
    ) : file(
    "${path.module}/policies/${var.environment}/${var.trust_policy_file}"
  )

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_iam_role_policy" "this" {
  name   = "${var.role_name}-permissions"
  role   = aws_iam_role.this.id
  policy = templatefile("${local.policy_dir}/${var.permissions_policy_file}", local.policy_values)
}

# One inline policy per extra file, so each area keeps its own policy.
resource "aws_iam_role_policy" "extra" {
  for_each = var.extra_policy_files

  name   = "${var.role_name}-${each.key}"
  role   = aws_iam_role.this.id
  policy = templatefile("${local.policy_dir}/${each.value}", local.policy_values)
}
