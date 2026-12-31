# dbt creates the tables; Terraform only owns the datasets that hold them.
locals {
  datasets = {
    raw                = "Raw snapshots of football-data.co.uk, all columns as text (ADR 0013)."
    football_fun_index = "Tables built by dbt, target `prod` (ADR 0013)."
  }
}

resource "google_bigquery_dataset" "datasets" {
  for_each = local.datasets

  dataset_id  = each.key
  description = each.value
  location    = "EU" # cannot be changed without building the tables again

  lifecycle {
    prevent_destroy = true # the tables would go with the dataset
  }

  depends_on = [google_project_service.apis]
}
