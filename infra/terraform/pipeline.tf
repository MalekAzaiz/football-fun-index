# The scheduled runs (ADR 0015). Same times as the Airflow DAGs (ADR 0012), in UK time.
locals {
  runs = {
    refresh = {
      schedule = "0 6,18 * * *"
      args     = []
    }
    retrain = {
      schedule = "0 7 * * 2"
      args     = ["--retrain"]
    }
  }
}

resource "google_cloud_run_v2_job" "pipeline" {
  for_each = local.runs

  name     = each.key
  location = var.region

  template {
    template {
      service_account = google_service_account.pipeline.email
      timeout         = "1800s"
      max_retries     = 1

      containers {
        image   = local.image
        command = ["sh", "cloud_pipeline.sh"]
        args    = each.value.args

        resources {
          limits = {
            cpu    = "1"
            memory = "2Gi"
          }
        }

        volume_mounts {
          name       = "bucket"
          mount_path = "/mnt/bucket"
        }
      }

      volumes {
        name = "bucket"
        gcs {
          bucket = google_storage_bucket.data.name
          # the user of the image, which is not root
          mount_options = ["uid=1000", "gid=1000"]
        }
      }
    }
  }

  lifecycle {
    # GitHub Actions chooses the version that runs (ADR 0017)
    ignore_changes = [template[0].template[0].containers[0].image, client, client_version]
  }

  depends_on = [google_storage_bucket_iam_member.pipeline_writes_files]
}

# The identity of the schedule. It can start these two jobs, and nothing else.
resource "google_service_account" "scheduler" {
  account_id   = "scheduler"
  display_name = "Scheduler"
  description  = "Starts the pipeline jobs."

  depends_on = [google_project_service.apis]
}

resource "google_cloud_run_v2_job_iam_member" "scheduler_starts_jobs" {
  for_each = google_cloud_run_v2_job.pipeline

  name     = each.value.name
  location = each.value.location
  role     = "roles/run.invoker"
  member   = google_service_account.scheduler.member
}

resource "google_cloud_scheduler_job" "pipeline" {
  for_each = local.runs

  name      = each.key
  region    = var.region
  schedule  = each.value.schedule
  time_zone = "Europe/London"

  http_target {
    http_method = "POST"
    uri         = "https://run.googleapis.com/v2/${google_cloud_run_v2_job.pipeline[each.key].id}:run"

    oauth_token {
      service_account_email = google_service_account.scheduler.email
    }
  }

  depends_on = [google_cloud_run_v2_job_iam_member.scheduler_starts_jobs]
}
