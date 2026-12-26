# The role and its policy were created outside Terraform, so they are
# imported instead of created.
import {
  to = module.aws_budget_role.aws_iam_role.this
  id = local.role_name
}

import {
  to = module.aws_budget_role.aws_iam_role_policy.this
  id = "${local.role_name}:${local.role_name}-permissions"
}

import {
  to = module.aws_budget_role.aws_iam_role_policy.extra["s3"]
  id = "${local.role_name}:${local.role_name}-s3"
}

import {
  to = module.aws_budget_role.aws_iam_role_policy.extra["iam"]
  id = "${local.role_name}:${local.role_name}-iam"
}

import {
  to = module.aws_budget_role.aws_iam_role_policy.extra["lambda"]
  id = "${local.role_name}:${local.role_name}-lambda"
}

import {
  to = module.aws_budget_role.aws_iam_role_policy.extra["ecr"]
  id = "${local.role_name}:${local.role_name}-ecr"
}

import {
  to = module.aws_budget_role.aws_iam_role_policy.extra["states"]
  id = "${local.role_name}:${local.role_name}-states"
}

import {
  to = module.aws_budget_role.aws_iam_role_policy.extra["sns"]
  id = "${local.role_name}:${local.role_name}-sns"
}
