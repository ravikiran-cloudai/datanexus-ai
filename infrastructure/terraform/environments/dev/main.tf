locals {
  role_name   = "${var.project_name}-tfc-${var.environment}"
  budget_name = "${var.project_name}-monthly-${var.environment}"
}

module "aws_budget_role" {
  source = "../../modules/iam"

  environment    = var.environment
  role_name      = local.role_name
  aws_account_id = var.aws_account_id

  role_description = "HCP Terraform deployment role for DataNexus AI"

  trust_policy_file       = "tfc-trust-policy-${var.environment}.json"
  permissions_policy_file = "budget-policy-${var.environment}.json"

  extra_policy_files = {
    s3 = "s3-policy-${var.environment}.json"
  }

  policy_variables = {
    budget_name = local.budget_name
  }
}

module "aws_budget" {
  source = "../../modules/budgets"

  budget_name        = local.budget_name
  aws_account_id     = var.aws_account_id
  monthly_budget_usd = var.monthly_budget_usd
  budget_alert_email = var.budget_alert_email

  alert_thresholds   = [50, 80, 100]
  forecast_threshold = 100

  depends_on = [module.aws_budget_role]
}

module "data_lake" {
  source = "../../modules/s3"

  for_each = toset(["bronze", "silver", "gold"])

  bucket_name = "${var.project_name}-lake-${each.key}-${var.environment}"
  data_layer  = each.key

  noncurrent_retention_days = 30
}
