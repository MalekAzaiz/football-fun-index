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

output "dashboard_url" {
  description = "The public dashboard."
  value       = google_cloud_run_v2_service.dashboard.uri
}

output "api_url" {
  description = "The public API. Its documentation is at /docs."
  value       = google_cloud_run_v2_service.api.uri
}

output "github_variables" {
  description = "Settings to add to the GitHub repository. They are not secrets."
  value = {
    GCP_PROJECT  = var.project_id
    GCP_PROVIDER = google_iam_workload_identity_pool_provider.github.name
    GCP_DEPLOYER = google_service_account.deployer.email
  }
}
