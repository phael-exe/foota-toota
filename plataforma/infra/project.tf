# Só as APIs que a plataforma usa; as que o GCP liga sozinho (logging, storage...) ficam fora.
locals {
  apis = toset([
    "aiplatform.googleapis.com", # o Claude dos agentes pelo Vertex AI (ADR 0019)
    "artifactregistry.googleapis.com",
    "compute.googleapis.com",
    "iamcredentials.googleapis.com",
    "iap.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
    "sts.googleapis.com",
  ])
}

resource "google_project_service" "this" {
  for_each = local.apis

  service = each.key
  # Tirar uma API daqui não a desliga no projeto: desligar derrubaria o que depende dela.
  disable_on_destroy = false
}
