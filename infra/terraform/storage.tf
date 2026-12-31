# Raw files and models, for the pipeline in the cloud (T5.5).
resource "google_storage_bucket" "data" {
  name     = "${var.project_id}-data"
  location = var.region

  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  depends_on = [google_project_service.apis]
}
