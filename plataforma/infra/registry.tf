resource "google_artifact_registry_repository" "soccer_hub" {
  repository_id = "soccer-hub"
  location      = local.region
  format        = "DOCKER"
  description   = "Imagens do Smart Soccer Hub"

  cleanup_policy_dry_run = false

  cleanup_policies {
    id     = "manter-5-mais-recentes"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }

  cleanup_policies {
    id     = "apagar-o-resto"
    action = "DELETE"
    condition {
      tag_state = "ANY"
    }
  }
}
