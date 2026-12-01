# O GitHub Actions publica sem chave guardada (ADR 0005): o token OIDC do workflow vira uma
# credencial de 1 hora do deployer. O provedor só aceita este repositório e a main.

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github"
  display_name              = "GitHub Actions"
}

resource "google_iam_workload_identity_pool_provider" "smart_soccer_hub" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "smart-soccer-hub"
  display_name                       = "smart-soccer-hub (main)"

  attribute_mapping = {
    "google.subject"          = "assertion.sub"
    "attribute.repository_id" = "assertion.repository_id"
    "attribute.ref"           = "assertion.ref"
  }
  # Pelos ids numéricos: um repositório recriado com o mesmo nome não passa.
  attribute_condition = "assertion.repository_id=='${local.github_repository_id}' && assertion.repository_owner_id=='${local.github_owner_id}' && assertion.ref=='refs/heads/main'"

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account_iam_member" "github_deployer" {
  service_account_id = google_service_account.deployer.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository_id/${local.github_repository_id}"
}
