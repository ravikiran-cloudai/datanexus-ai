data "aws_caller_identity" "current" {}

output "aws_authentication_verified" {
  value = length(data.aws_caller_identity.current.account_id) == 12
}