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

  trust_policy_template_vars = {
    aws_account_id = var.aws_account_id
  }

  extra_policy_files = {
    s3     = "s3-policy-${var.environment}.json"
    iam    = "iam-policy-${var.environment}.json"
    lambda = "lambda-deploy-policy-${var.environment}.json"
    ecr    = "ecr-policy-${var.environment}.json"
    states = "step-functions-deploy-policy-${var.environment}.json"
    sns    = "sns-deploy-policy-${var.environment}.json"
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

module "artifacts" {
  source = "../../modules/s3"

  bucket_name = "${var.project_name}-artifacts-${var.environment}"
  data_layer  = "artifacts"

  noncurrent_retention_days = 30
}

module "lambda_bronze_verify_role" {
  source = "../../modules/iam"

  environment    = var.environment
  role_name      = "${var.project_name}-bronze-verify-exec-${var.environment}"
  aws_account_id = var.aws_account_id

  role_description = "Execution role for the bronze verify Lambda"

  trust_policy_file       = "lambda-trust-policy-${var.environment}.json"
  permissions_policy_file = "lambda-bronze-verify-policy-${var.environment}.json"

  policy_variables = {
    aws_region    = "ca-central-1"
    bronze_bucket = "${var.project_name}-lake-bronze-${var.environment}"
    function_name = "${var.project_name}-bronze-verify-${var.environment}"
  }
}

module "github_artifact_role" {
  source = "../../modules/iam"

  environment    = var.environment
  role_name      = "${var.project_name}-github-artifact-${var.environment}"
  aws_account_id = var.aws_account_id

  role_description = "GitHub Actions role for publishing Lambda packages"

  trust_policy_file       = "github-artifact-trust-policy-${var.environment}.json"
  permissions_policy_file = "github-artifact-publisher-policy-${var.environment}.json"

  trust_policy_template_vars = {
    aws_account_id = var.aws_account_id
    github_subject = var.github_oidc_subject
  }

  policy_variables = {
    artifacts_bucket = "${var.project_name}-artifacts-${var.environment}"
  }
}


module "bronze_verify_lambda" {
  source = "../../modules/lambda"

  function_name = "${var.project_name}-bronze-verify-${var.environment}"

  description = "Validates Olist Bronze source files and manifest"

  execution_role_arn = module.lambda_bronze_verify_role.role_arn

  runtime = "python3.12"
  handler = "lambda_function.lambda_handler"

  s3_bucket = "${var.project_name}-artifacts-${var.environment}"
  s3_key    = var.bronze_verify_artifact_key

  memory_size  = 256
  timeout      = 60
  architecture = "x86_64"

  environment_variables = {
    BRONZE_BUCKET = module.data_lake["bronze"].bucket_name
  }

  create_log_group   = true
  log_retention_days = 7

  # Create the role and its permissions before the function
  depends_on = [module.lambda_bronze_verify_role]
}


module "silver_process_ecr" {
  source = "../../modules/ecr"

  repository_name = "${var.project_name}-silver-process-${var.environment}"
}


module "github_ecr_role" {
  source = "../../modules/iam"

  environment    = var.environment
  role_name      = "${var.project_name}-github-ecr-${var.environment}"
  aws_account_id = var.aws_account_id

  role_description = "GitHub Actions role for publishing Docker images to ECR"

  trust_policy_file = "github-artifact-trust-policy-${var.environment}.json"

  permissions_policy_file = "github-ecr-publisher-policy-${var.environment}.json"

  trust_policy_template_vars = {
    aws_account_id = var.aws_account_id
    github_subject = var.github_oidc_subject
  }

  policy_variables = {
    silver_repository_arn = module.silver_process_ecr.repository_arn
    gold_repository_arn   = module.gold_process_ecr.repository_arn
  }
}


module "silver_process_role" {
  source = "../../modules/iam"

  environment    = var.environment
  aws_account_id = var.aws_account_id

  role_name = "${var.project_name}-silver-process-exec-${var.environment}"

  role_description = "Execution role for Silver processing Lambda"

  trust_policy_file       = "silver-process-trust-policy-${var.environment}.json"
  permissions_policy_file = "silver-process-permissions-policy-${var.environment}.json"

  policy_variables = {
    aws_account_id     = var.aws_account_id
    aws_region         = "ca-central-1"
    bronze_bucket      = "${var.project_name}-lake-bronze-${var.environment}"
    silver_bucket      = "${var.project_name}-lake-silver-${var.environment}"
    function_name      = "${var.project_name}-silver-process-${var.environment}"
    ecr_repository_arn = module.silver_process_ecr.repository_arn
  }
}


module "silver_process_lambda" {
  source = "../../modules/lambda"

  function_name = "${var.project_name}-silver-process-${var.environment}"
  description   = "Processes Bronze CSV into Silver Parquet"

  execution_role_arn = module.silver_process_role.role_arn

  package_type = "Image"

  image_uri = "${module.silver_process_ecr.repository_url}@${var.silver_process_image_digest}"

  memory_size            = 2048
  timeout                = 300
  ephemeral_storage_size = 1024

  log_retention_days = 7

  environment_variables = {
    BRONZE_BUCKET = "${var.project_name}-lake-bronze-${var.environment}"
    SILVER_BUCKET = "${var.project_name}-lake-silver-${var.environment}"
  }

  # Create the role and its permissions before the function
  depends_on = [module.silver_process_role]
}


module "gold_process_ecr" {
  source = "../../modules/ecr"

  repository_name = "${var.project_name}-gold-process-${var.environment}"
}

module "gold_process_exec_role" {
  source = "../../modules/iam"

  environment    = var.environment
  role_name      = "${var.project_name}-gold-process-exec-${var.environment}"
  aws_account_id = var.aws_account_id

  role_description = "Execution role for Gold analytics Lambda"

  trust_policy_file       = "gold-process-trust-policy-${var.environment}.json"
  permissions_policy_file = "gold-process-exec-policy-${var.environment}.json"

  policy_variables = {
    aws_account_id = var.aws_account_id
    aws_region     = "ca-central-1"

    silver_bucket = "${var.project_name}-lake-silver-${var.environment}"
    gold_bucket   = "${var.project_name}-lake-gold-${var.environment}"

    function_name = "${var.project_name}-gold-process-${var.environment}"

    ecr_repository_arn = "arn:aws:ecr:ca-central-1:${var.aws_account_id}:repository/${var.project_name}-gold-process-${var.environment}"
  }
}

module "gold_process_lambda" {
  source = "../../modules/lambda"

  function_name = "${var.project_name}-gold-process-${var.environment}"
  description   = "Builds Gold analytics tables from Silver Parquet"

  execution_role_arn = module.gold_process_exec_role.role_arn

  package_type = "Image"

  image_uri = "${module.gold_process_ecr.repository_url}@${var.gold_process_image_digest}"

  memory_size            = 1024
  timeout                = 300
  ephemeral_storage_size = 1024

  log_retention_days = 7

  environment_variables = {
    SILVER_BUCKET = module.data_lake["silver"].bucket_name
    GOLD_BUCKET   = module.data_lake["gold"].bucket_name
  }

  # Create the role and its permissions before the function
  depends_on = [module.gold_process_exec_role]
}


module "olist_pipeline_exec_role" {
  source = "../../modules/iam"

  environment    = var.environment
  role_name      = "${var.project_name}-olist-pipeline-exec-${var.environment}"
  aws_account_id = var.aws_account_id

  role_description = "Execution role for Olist Step Functions data pipeline"

  trust_policy_file       = "step-functions-trust-policy-${var.environment}.json"
  permissions_policy_file = "step-functions-exec-policy-${var.environment}.json"

  trust_policy_template_vars = {
    aws_account_id     = var.aws_account_id
    aws_region         = "ca-central-1"
    state_machine_name = "${var.project_name}-olist-pipeline-${var.environment}"
  }

  policy_variables = {
    bronze_lambda_arn = "arn:aws:lambda:ca-central-1:${var.aws_account_id}:function:${var.project_name}-bronze-verify-${var.environment}"

    silver_lambda_arn = "arn:aws:lambda:ca-central-1:${var.aws_account_id}:function:${var.project_name}-silver-process-${var.environment}"

    gold_lambda_arn = "arn:aws:lambda:ca-central-1:${var.aws_account_id}:function:${var.project_name}-gold-process-${var.environment}"

    alerts_topic_arn = module.pipeline_alerts.topic_arn
  }
}

module "pipeline_alerts" {
  source = "../../modules/sns"

  topic_name   = "${var.project_name}-pipeline-alerts-${var.environment}"
  display_name = "DataNexus Pipeline"
  alert_email  = var.budget_alert_email

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

module "olist_pipeline" {
  source = "../../modules/step_functions"

  state_machine_name = "${var.project_name}-olist-pipeline-${var.environment}"

  role_arn = module.olist_pipeline_exec_role.role_arn

  workflow_file = "olist-pipeline-${var.environment}.asl.json"

  environment = var.environment

  workflow_variables = {
    bronze_lambda_arn = "arn:aws:lambda:ca-central-1:${var.aws_account_id}:function:${var.project_name}-bronze-verify-${var.environment}"

    silver_lambda_arn = "arn:aws:lambda:ca-central-1:${var.aws_account_id}:function:${var.project_name}-silver-process-${var.environment}"

    gold_lambda_arn = "arn:aws:lambda:ca-central-1:${var.aws_account_id}:function:${var.project_name}-gold-process-${var.environment}"

    alerts_topic_arn = module.pipeline_alerts.topic_arn
  }

  log_retention_days = 7

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }

  # Wait for the role's permissions, not only the role itself.
  depends_on = [module.olist_pipeline_exec_role]
}

module "github_postgres_load_role" {
  source = "../../modules/iam"

  environment    = var.environment
  role_name      = "${var.project_name}-github-postgres-load-${var.environment}"
  aws_account_id = var.aws_account_id

  role_description = "GitHub Actions role for reading Gold data and loading PostgreSQL"

  trust_policy_file       = "github-artifact-trust-policy-${var.environment}.json"
  permissions_policy_file = "github-postgres-load-policy-${var.environment}.json"

  trust_policy_template_vars = {
    aws_account_id = var.aws_account_id
    github_subject = var.github_oidc_subject
  }

  policy_variables = {
    gold_bucket = "${var.project_name}-lake-gold-${var.environment}"
  }
}

