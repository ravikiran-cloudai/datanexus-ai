
output "data_lake_buckets" {
  description = "Data lake bucket names"

  value = {
    for layer, bucket in module.data_lake :
    layer => bucket.bucket_name
  }
}


output "bronze_verify_lambda_arn" {
  description = "ARN of the Bronze verification Lambda"
  value       = module.bronze_verify_lambda.function_arn
}

output "bronze_verify_lambda_name" {
  description = "Name of the Bronze verification Lambda"
  value       = module.bronze_verify_lambda.function_name
}

