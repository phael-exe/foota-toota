terraform {
  required_version = "= 1.16.5"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "= 8.5.0"
    }
  }

  # O bucket do state é criado à mão: ele precisa existir antes do primeiro state.
  backend "gcs" {
    bucket = "smart-soccer-hub-tfstate"
    prefix = "prod"
  }
}

provider "google" {
  project = local.project
  region  = local.region
  zone    = local.zone
}
