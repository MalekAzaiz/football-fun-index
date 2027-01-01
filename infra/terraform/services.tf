# The public app (ADR 0016): the prediction API, and the dashboard that calls it.

# The identity of both services. It can read the bucket, and nothing else.
resource "google_service_account" "app" {
  account_id   = "app-reader" # Google wants six characters at least
  display_name = "App"
  description  = "Serves the API and the dashboard."

  depends_on = [google_project_service.apis]
}

resource "google_storage_bucket_iam_member" "app_reads_files" {
  bucket = google_storage_bucket.data.name
  role   = "roles/storage.objectViewer"
  member = google_service_account.app.member
}

resource "google_cloud_run_v2_service" "api" {
  name     = "api"
  location = var.region

  template {
    service_account = google_service_account.app.email

    # Stops when nobody uses it. One copy at most, to limit the cost.
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }

    containers {
      image   = local.image
      command = ["python", "-m", "uvicorn", "serving.api.main:app"]
      args    = ["--host", "0.0.0.0", "--port", "8000"]

      ports {
        container_port = 8000
      }
      resources {
        cpu_idle = true # pay only while a request or a page is open
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }
      volume_mounts {
        name       = "bucket"
        mount_path = "/app/data"
      }
    }

    volumes {
      name = "bucket"
      gcs {
        bucket        = google_storage_bucket.data.name
        read_only     = true
        mount_options = ["uid=1000", "gid=1000"]
      }
    }
  }

  lifecycle {
    # GitHub Actions chooses the version that runs (ADR 0017)
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }

  depends_on = [google_storage_bucket_iam_member.app_reads_files]
}

resource "google_cloud_run_v2_service" "dashboard" {
  name     = "dashboard"
  location = var.region

  template {
    service_account = google_service_account.app.email
    # A page keeps one connection open. With the default limit it would drop every 5 minutes.
    timeout = "3600s"

    # Stops when nobody uses it. One copy at most, to limit the cost.
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }

    containers {
      image   = local.image
      command = ["python", "-m", "streamlit", "run", "serving/dashboard/app.py"]
      args = [
        "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true",
        "--browser.gatherUsageStats=false",
      ]

      env {
        name  = "API_URL"
        value = google_cloud_run_v2_service.api.uri
      }

      ports {
        container_port = 8501
      }
      resources {
        cpu_idle = true # pay only while a request or a page is open
        limits = {
          cpu    = "1"
          memory = "1Gi"
        }
      }
      volume_mounts {
        name       = "bucket"
        mount_path = "/app/data"
      }
    }

    volumes {
      name = "bucket"
      gcs {
        bucket        = google_storage_bucket.data.name
        read_only     = true
        mount_options = ["uid=1000", "gid=1000"]
      }
    }
  }

  lifecycle {
    # GitHub Actions chooses the version that runs (ADR 0017)
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }

  depends_on = [google_storage_bucket_iam_member.app_reads_files]
}

# Open to everyone. To take the app offline at once, see README.md here.
resource "google_cloud_run_v2_service_iam_member" "public" {
  for_each = {
    api       = google_cloud_run_v2_service.api
    dashboard = google_cloud_run_v2_service.dashboard
  }

  name     = each.value.name
  location = each.value.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}
