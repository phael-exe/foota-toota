# Uma conta por serviço, cada uma com o mínimo. As permissões são *_member (aditivas): o
# Terraform cuida só das que declara e não apaga as que o GCP cria (agentes de serviço, dono).

resource "google_service_account" "db" {
  account_id   = "soccer-hub-db"
  display_name = "VM do Postgres do Smart Soccer Hub"
}

resource "google_service_account" "api" {
  account_id   = "soccer-hub-api"
  display_name = "API do Smart Soccer Hub (Cloud Run)"
}

resource "google_service_account" "web" {
  account_id   = "soccer-hub-web"
  display_name = "Web do Smart Soccer Hub (Cloud Run)"
}

resource "google_service_account" "mcp" {
  account_id   = "soccer-hub-mcp"
  display_name = "MCP do chat do Smart Soccer Hub (Cloud Run)"
}

resource "google_service_account" "agents" {
  account_id   = "soccer-hub-agents"
  display_name = "Agentes do chat do Smart Soccer Hub (Cloud Run)"
}

resource "google_service_account" "deployer" {
  account_id   = "soccer-hub-deployer"
  display_name = "Deploy pelo GitHub Actions"
}

# VM: logs e métricas do agente do COS, a imagem do Postgres, a senha e o backup.
resource "google_project_iam_member" "db" {
  for_each = toset(["roles/logging.logWriter", "roles/monitoring.metricWriter"])
  project  = local.project
  role     = each.key
  member   = google_service_account.db.member
}

resource "google_artifact_registry_repository_iam_member" "db_reader" {
  repository = google_artifact_registry_repository.soccer_hub.name
  location   = local.region
  role       = "roles/artifactregistry.reader"
  member     = google_service_account.db.member
}

resource "google_secret_manager_secret_iam_member" "db_password" {
  secret_id = google_secret_manager_secret.this["db-password"].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.db.member
}

resource "google_storage_bucket_iam_member" "db_backups" {
  bucket = google_storage_bucket.backups.name
  role   = "roles/storage.objectCreator" # grava dumps; não lê nem apaga
  member = google_service_account.db.member
}

# API: só os seus segredos.
resource "google_secret_manager_secret_iam_member" "api" {
  for_each  = toset(["auth-secret", "database-url", "google-client-secret", "youtube-api-key"])
  secret_id = google_secret_manager_secret.this[each.key].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.api.member
}

# A API lê a lista do chat; os agentes, as chaves da Anthropic e da OpenAI. O MCP não lê segredo
# nenhum.
resource "google_secret_manager_secret_iam_member" "api_chat" {
  secret_id = google_secret_manager_secret.this["chat-emails-permitidos"].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.api.member
}

resource "google_secret_manager_secret_iam_member" "agents" {
  secret_id = google_secret_manager_secret.this["anthropic-api-key"].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.agents.member
}

resource "google_secret_manager_secret_iam_member" "agents_openai" {
  secret_id = google_secret_manager_secret.this["openai-api-key"].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.agents.member
}

# O Claude pelo Vertex AI (ADR 0019): os agentes chamam o rawPredict dos modelos da Anthropic no
# projeto. A leitura da chave da Anthropic fica, para o rollback não depender de IAM.
resource "google_project_iam_member" "agents_vertex" {
  count   = local.claude_pelo_vertex ? 1 : 0
  project = local.project
  role    = "roles/aiplatform.user"
  member  = google_service_account.agents.member
}

# Deploy (ADR 0005): envia imagens, publica no Cloud Run e age só como as contas dos serviços.
resource "google_artifact_registry_repository_iam_member" "deployer_writer" {
  repository = google_artifact_registry_repository.soccer_hub.name
  location   = local.region
  role       = "roles/artifactregistry.writer"
  member     = google_service_account.deployer.member
}

resource "google_project_iam_member" "deployer_run" {
  project = local.project
  role    = "roles/run.developer"
  member  = google_service_account.deployer.member
}

resource "google_service_account_iam_member" "deployer_acts_as" {
  for_each = {
    api    = google_service_account.api.name
    web    = google_service_account.web.name
    mcp    = google_service_account.mcp.name
    agents = google_service_account.agents.name
  }
  service_account_id = each.value
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.deployer.member
}
