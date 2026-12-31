# The identity of the scheduled runs. No key: a key file can leak, so services and people act as
# this account through Google's own sign-in instead.
resource "google_service_account" "pipeline" {
  account_id   = "pipeline"
  display_name = "Pipeline"
  description  = "Loads the raw data, runs dbt and trains the model."

  depends_on = [google_project_service.apis]
}

# Run queries in the project. This gives no access to any table.
resource "google_project_iam_member" "pipeline_runs_queries" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = google_service_account.pipeline.member
}

# Read and write tables, in these datasets only
resource "google_bigquery_dataset_iam_member" "pipeline_writes_tables" {
  for_each = google_bigquery_dataset.datasets

  dataset_id = each.value.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = google_service_account.pipeline.member
}

# Read and write files, in this bucket only
resource "google_storage_bucket_iam_member" "pipeline_writes_files" {
  bucket = google_storage_bucket.data.name
  role   = "roles/storage.objectUser"
  member = google_service_account.pipeline.member
}
