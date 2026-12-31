# The Docker images, built from the Dockerfile of the project.
resource "google_artifact_registry_repository" "images" {
  repository_id = "football-fun-index"
  format        = "DOCKER"
  location      = var.region

  # About 0.5 GB per version: without this, each one would add to the bill
  cleanup_policies {
    id     = "keep-the-last-two"
    action = "KEEP"
    most_recent_versions {
      keep_count = 2
    }
  }
  cleanup_policies {
    id     = "delete-the-others"
    action = "DELETE"
    condition {
      tag_state = "ANY"
    }
  }

  depends_on = [google_project_service.apis]
}

locals {
  image = "${google_artifact_registry_repository.images.registry_uri}/app:${var.image_tag}"
}
