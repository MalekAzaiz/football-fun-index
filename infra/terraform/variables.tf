variable "project_id" {
  description = "ID of the Google Cloud project."
  type        = string
}

variable "region" {
  description = "Where the bucket is. Cloud Run will use the same region (T5.5)."
  type        = string
  default     = "europe-west1"
}
