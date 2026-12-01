# Só a "caixa" de cada segredo e quem a lê. Os valores são postos à mão
# (gcloud secrets versions add): no Terraform, ficariam em texto puro no state.

locals {
  secrets = toset([
    "db-password", "auth-secret", "database-url", "google-client-secret",
    # O chat: as chaves da Anthropic e da OpenAI, a reserva (só os agentes), e os e-mails liberados
    # (só a API).
    "anthropic-api-key", "openai-api-key", "chat-emails-permitidos",
    # Os vídeos do chat (ADR 0014): a chave da YouTube Data API, lida só pela API.
    "youtube-api-key",
  ])
}

resource "google_secret_manager_secret" "this" {
  for_each  = local.secrets
  secret_id = each.key

  replication {
    user_managed {
      replicas {
        location = local.region
      }
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}
