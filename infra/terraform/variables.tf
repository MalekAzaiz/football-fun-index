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
  description = "Docker image used to create the services and jobs. Later, GitHub Actions changes it."
  type        = string
}

variable "github_repository" {
  description = "GitHub repository that may deploy, as owner/name."
  type        = string
  default     = "MalekAzaiz/football-fun-index"
}
