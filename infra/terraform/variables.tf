variable "project_id" {
  description = "ID of the Google Cloud project."
  type        = string
}

variable "region" {
  description = "Where the bucket is. Cloud Run uses the same region."
  type        = string
  default     = "europe-west1"
}

variable "image_tag" {
  description = "Version of the Docker image to run, for example v1."
  type        = string
}
