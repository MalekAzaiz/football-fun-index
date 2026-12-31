output "data_bucket" {
  description = "Bucket for the raw files and the models."
  value       = google_storage_bucket.data.name
}

output "pipeline_service_account" {
  description = "Identity of the scheduled runs."
  value       = google_service_account.pipeline.email
}

output "image" {
  description = "Full name of the Docker image to build and push."
  value       = local.image
}
