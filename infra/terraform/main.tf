# The Google Cloud resources of the project (ADR 0014). How to use it: see README.md here.

terraform {
  required_version = "~> 1.17"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
  }

  # What Terraform knows about the resources is kept in a private bucket, created once by hand.
  # Its name comes from backend.hcl.
  backend "gcs" {
    prefix = "football-fun-index"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
  # count the calls on this project, not on the default one of the computer
  billing_project       = var.project_id
  user_project_override = true
}

resource "google_project_service" "apis" {
  for_each = toset([
    "artifactregistry.googleapis.com",
    "bigquery.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "cloudscheduler.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "run.googleapis.com",
    "storage.googleapis.com",
    "sts.googleapis.com",
  ])

  service            = each.value
  disable_on_destroy = false
}
