# A imagem no ar é trocada pelo CI a cada deploy (ADR 0005): o Terraform cuida do resto da
# configuração e ignora a imagem, senão todo plan mostraria diferença.

locals {
  # Os campos que o gcloud do deploy reescreve a cada publicação.
  deployed_by_ci = ["client", "client_version"]
}

resource "google_cloud_run_v2_service" "api" {
  name                = "soccer-hub-api"
  location            = local.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = true

  template {
    service_account = google_service_account.api.email
    # O pool (db.py) é de até 8 conexões por instância: 2 x 8 cabe nas 25 do Cloud SQL e nas 40 da
    # VM (a conta inteira no cloudsql.tf).
    max_instance_request_concurrency = 40
    timeout                          = "300s"

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    # A saída para endereços privados entra na sub-rede e chega ao Postgres da VM.
    vpc_access {
      egress = "PRIVATE_RANGES_ONLY"
      network_interfaces {
        network    = google_compute_network.vpc.name
        subnetwork = google_compute_subnetwork.main.name
      }
    }

    # O Cloud SQL (ADR 0018), só com `local.banco = "cloudsql"`: o socket em /cloudsql/<conexão>.
    dynamic "volumes" {
      for_each = local.cloudsql_conexoes
      content {
        name = "cloudsql"
        cloud_sql_instance {
          instances = [volumes.value]
        }
      }
    }

    containers {
      image   = "${local.registry}/api:latest"
      command = ["python"]
      args    = ["-m", "soccer_hub_api"] # só o servidor; a migration roda no job

      resources {
        # Os dados de futebol (todas as ligas do bucket, com os fatores das ligas com modelo) ficam
        # na memória: ~710 MB na carga e até ~930 MB depois de algumas recargas, quando o retrato
        # novo e o antigo convivem.
        limits            = { cpu = "1", memory = "2Gi" }
        startup_cpu_boost = true
        cpu_idle          = true # CPU cobrada só durante a requisição: o que mantém o custo no gratuito
      }

      dynamic "volume_mounts" {
        for_each = local.cloudsql_conexoes
        content {
          name       = "cloudsql"
          mount_path = "/cloudsql"
        }
      }

      env {
        name  = "FUTEBOL_FONTE"
        value = local.futebol_fonte
      }
      env {
        name  = "FUTEBOL_LIGAS_OCULTAS"
        value = local.futebol_ligas_ocultas
      }
      env {
        name  = "APP_URL"
        value = local.web_url
      }
      env {
        name  = "GOOGLE_CLIENT_ID"
        value = local.google_client_id
      }
      env {
        name  = "LOG_LEVEL"
        value = "info"
      }
      env {
        name  = "CHAT_AGENTES_URL"
        value = local.agentes_url
      }
      # A lista do chat é configuração, não credencial: vale a versão mais recente, lida quando a
      # instância sobe. Para liberar alguém, uma versão nova do segredo e uma revisão nova da API.
      env {
        name = "CHAT_EMAILS_PERMITIDOS"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.this["chat-emails-permitidos"].secret_id
            version = "latest"
          }
        }
      }

      # Versões fixas: um segredo novo só entra num deploy consciente. A chave do YouTube (ADR 0014)
      # precisa da versão 1 antes do apply: gcloud secrets versions add youtube-api-key
      # O DATABASE_URL segue a `local.banco` (cloudsql.tf): o da VM ou o do Cloud SQL.
      dynamic "env" {
        for_each = {
          DATABASE_URL         = local.database_url
          AUTH_SECRET          = { secret = "auth-secret", version = "1" }
          GOOGLE_CLIENT_SECRET = { secret = "google-client-secret", version = "1" }
          YOUTUBE_API_KEY      = { secret = "youtube-api-key", version = "1" }
        }
        content {
          name = env.key
          value_source {
            secret_key_ref {
              secret  = env.value.secret
              version = env.value.version
            }
          }
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }

  depends_on = [
    google_secret_manager_secret_iam_member.api,
    google_secret_manager_secret_iam_member.api_chat,
    google_secret_manager_secret_iam_member.api_database_url_cloudsql,
    google_project_iam_member.api_cloudsql,
  ]
}

resource "google_cloud_run_v2_service" "web" {
  name                = "soccer-hub-web"
  location            = local.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = true

  template {
    service_account                  = google_service_account.web.email
    max_instance_request_concurrency = 80
    timeout                          = "300s"

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      image = "${local.registry}/web:latest"

      resources {
        limits            = { cpu = "1", memory = "512Mi" }
        startup_cpu_boost = true
        cpu_idle          = true # CPU cobrada só durante a requisição: o que mantém o custo no gratuito
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }
}

# O chat (ADR 0011). Os dois serviços são privados: o Cloud Run só deixa passar o ID token de quem
# tem o run.invoker. A API chama os agentes; os agentes chamam o MCP; o MCP lê a API pública.
resource "google_cloud_run_v2_service" "mcp" {
  name                = "soccer-hub-mcp"
  location            = local.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = true

  template {
    service_account                  = google_service_account.mcp.email
    max_instance_request_concurrency = 40
    timeout                          = "60s"

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      image = local.imagem_inicial

      resources {
        limits            = { cpu = "1", memory = "512Mi" }
        startup_cpu_boost = true
        cpu_idle          = true
      }

      env {
        name  = "MCP_API_URL"
        value = local.api_url
      }
      env {
        name  = "LOG_LEVEL"
        value = "info"
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }
}

resource "google_cloud_run_v2_service" "agents" {
  name                = "soccer-hub-agents"
  location            = local.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = true

  template {
    service_account                  = google_service_account.agents.email
    max_instance_request_concurrency = 20
    # O run tem teto de 75 s e a API corta em 90 s; o Cloud Run não é quem decide.
    timeout = "300s"

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      image = local.imagem_inicial

      resources {
        limits            = { cpu = "1", memory = "1Gi" }
        startup_cpu_boost = true
        cpu_idle          = true
      }

      env {
        name  = "AGENTS_MCP_URL"
        value = "${local.mcp_url}/mcp"
      }
      env {
        name  = "AGENTS_MODEL"
        value = "claude-haiku-5-5"
      }
      env {
        name  = "LOG_LEVEL"
        value = "info"
      }
      # Por onde vai o Claude (ADR 0019, `local.claude_pelo_vertex`): pelo Vertex AI, com a conta
      # de serviço e sem chave (os agentes recusam a chave junto com o Vertex); ou pela API da
      # Anthropic, com a chave do Secret Manager.
      env {
        name  = "AGENTS_LLM_PROVEDOR"
        value = local.claude_pelo_vertex ? "vertex" : "anthropic"
      }
      dynamic "env" {
        for_each = {
          for nome, valor in {
            AGENTS_VERTEX_PROJETO = local.project
            AGENTS_VERTEX_REGIAO  = local.vertex_regiao
          } : nome => valor if local.claude_pelo_vertex
        }
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = local.claude_pelo_vertex ? [] : ["ANTHROPIC_API_KEY"]
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.this["anthropic-api-key"].secret_id
              version = "2"
            }
          }
        }
      }
      # A reserva do Claude (ADR 0012) e a moderação dos guardrails (ADR 0013), só com a chave da
      # OpenAI (`local.com_openai`). Para ligar: gcloud secrets versions add openai-api-key, e
      # `com_openai = true`. Sem ela, o Claude atende sozinho e o classificador filtra sozinho.
      dynamic "env" {
        for_each = local.com_openai ? ["OPENAI_API_KEY"] : []
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.this["openai-api-key"].secret_id
              version = "1"
            }
          }
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }

  depends_on = [
    google_secret_manager_secret_iam_member.agents,
    google_secret_manager_secret_iam_member.agents_openai,
    google_project_iam_member.agents_vertex,
  ]
}

# Quem chama quem: só a API invoca os agentes, e só os agentes invocam o MCP.
resource "google_cloud_run_v2_service_iam_member" "agents_invoker" {
  name     = google_cloud_run_v2_service.agents.name
  location = local.region
  role     = "roles/run.invoker"
  member   = google_service_account.api.member
}

resource "google_cloud_run_v2_service_iam_member" "mcp_invoker" {
  name     = google_cloud_run_v2_service.mcp.name
  location = local.region
  role     = "roles/run.invoker"
  member   = google_service_account.agents.member
}

# O site e a API são públicos; a proteção é o login da API.
resource "google_cloud_run_v2_service_iam_member" "public" {
  for_each = { api = google_cloud_run_v2_service.api.name, web = google_cloud_run_v2_service.web.name }
  name     = each.value
  location = local.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}

resource "google_cloud_run_v2_job" "migrate" {
  name                = "soccer-hub-migrate"
  location            = local.region
  deletion_protection = true

  template {
    task_count = 1

    template {
      service_account       = google_service_account.api.email
      max_retries           = 0 # repetir uma migration pela metade pode piorar
      timeout               = "300s"
      execution_environment = "EXECUTION_ENVIRONMENT_GEN2"

      vpc_access {
        egress = "PRIVATE_RANGES_ONLY"
        network_interfaces {
          network    = google_compute_network.vpc.name
          subnetwork = google_compute_subnetwork.main.name
        }
      }

      # O Cloud SQL (ADR 0018), como na API: só com `local.banco = "cloudsql"`.
      dynamic "volumes" {
        for_each = local.cloudsql_conexoes
        content {
          name = "cloudsql"
          cloud_sql_instance {
            instances = [volumes.value]
          }
        }
      }

      containers {
        image   = "${local.registry}/api:latest"
        command = ["alembic"]
        args    = ["upgrade", "head"]

        resources {
          limits = { cpu = "1", memory = "512Mi" }
        }

        dynamic "volume_mounts" {
          for_each = local.cloudsql_conexoes
          content {
            name       = "cloudsql"
            mount_path = "/cloudsql"
          }
        }

        env {
          name = "DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = local.database_url.secret
              version = local.database_url.version
            }
          }
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].template[0].containers[0].image, client, client_version]
  }

  depends_on = [
    google_secret_manager_secret_iam_member.api_database_url_cloudsql,
    google_project_iam_member.api_cloudsql,
  ]
}
