
output "data_lake_buckets" {
  description = "Data lake bucket names"

  value = {
    for layer, bucket in module.data_lake :
    layer => bucket.bucket_name
  }
}

