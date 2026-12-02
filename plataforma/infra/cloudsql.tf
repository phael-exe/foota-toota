# O Postgres no Cloud SQL (ADR 0018). A instância convive com a VM (database.tf) até a virada:
# `local.banco` decide qual banco a API e o job de migration usam, e voltar é trocar de novo.
# A VM, o disco e o backup por cron só saem num PR à parte, depois de o Cloud SQL se provar.

locals {
  # "vm": o Postgres da VM (o segredo database-url, versão 1). "cloudsql": a instância abaixo, pelo
  # socket que o Cloud Run monta em /cloudsql. Um valor fora desses dois para o plan com erro.
  banco = "vm"

  cloudsql_instancia = "soccer-hub-pg"
  # O menor tier com núcleo compartilhado (0,6 GB). O max_connections segue o padrão dele (25) e é
  # declarado para a conta do pool ter uma fonte: 2 instâncias da API x 8 (POOL_SIZE 5 +
  # MAX_OVERFLOW 3, no db.py) + 1 do job + 3 reservadas ao superusuário + folga para o admin.
  # Subir de tier (db-g1-small, 50 conexões) é trocar aqui; a instância reinicia (~1 min).
  cloudsql_tier            = "db-f1-micro"
  cloudsql_max_connections = 25

  # Incrementar troca a senha do usuário e grava uma versão nova do segredo no mesmo apply. A API
  # e o job leem a versão que o Terraform criou, então a revisão nova já sai com a senha nova.
  cloudsql_senha_versao = 1

  # O DATABASE_URL da API e do job (run.tf), escolhido pela `local.banco`.
  database_url = {
    vm = { secret = "database-url", version = "1" }
    cloudsql = {
      secret  = google_secret_manager_secret.database_url_cloudsql.secret_id
      version = google_secret_manager_secret_version.database_url_cloudsql.version
    }
  }[local.banco]

  # O volume do Cloud SQL nos serviços: só com a virada feita.
  cloudsql_conexoes = local.banco == "cloudsql" ? [google_sql_database_instance.main.connection_name] : []
}

resource "google_project_service" "sqladmin" {
  service = "sqladmin.googleapis.com"
  # Como no project.tf: sair daqui não desliga a API no projeto.
  disable_on_destroy = false
}

resource "google_sql_database_instance" "main" {
  name             = local.cloudsql_instancia
  region           = local.region
  database_version = "POSTGRES_18" # a mesma versão maior da VM (postgres:18.6-alpine)

  # As duas travas: a do Terraform e a do GCP (settings.deletion_protection_enabled).
  deletion_protection = true

  settings {
    # O Postgres 16+ nasce Enterprise Plus, que não aceita núcleo compartilhado.
    edition           = "ENTERPRISE"
    tier              = local.cloudsql_tier
    availability_type = "ZONAL" # o REGIONAL (HA) dobra o custo
    disk_type         = "PD_SSD"
    disk_size         = 10 # o mínimo; o banco hoje tem poucos MB
    disk_autoresize   = true
    # Teto do crescimento automático: um vazamento não vira conta.
    disk_autoresize_limit = 20

    deletion_protection_enabled = true

    user_labels = {
      app = "soccer-hub"
    }

    database_flags {
      name  = "max_connections"
      value = tostring(local.cloudsql_max_connections)
    }

    # Backup diário às 06:00 UTC (03:00 em Brasília, a hora do cron da VM), 7 guardados, e os logs
    # de transação de 7 dias para restaurar em qualquer ponto (PITR): o RPO cai de 24 h para minutos.
    backup_configuration {
      enabled                        = true
      start_time                     = "06:00"
      point_in_time_recovery_enabled = true
      transaction_log_retention_days = 7

      backup_retention_settings {
        retained_backups = 7
        retention_unit   = "COUNT"
      }
    }

    # Domingo, 07:00 UTC (04:00 em Brasília): depois do backup, na hora de menos uso.
    maintenance_window {
      day          = 7
      hour         = 7
      update_track = "stable"
    }

    # IP público sem nenhuma rede autorizada: ninguém conecta direto. A API e o job chegam pelo
    # conector embutido do Cloud Run (o socket em /cloudsql), autorizado pelo IAM
    # (roles/cloudsql.client), e quem administra, pelo cloud-sql-proxy. Os dois usam certificado de
    # cliente, que o ssl_mode passa a exigir. O IP privado pediria o Private Service Access (uma
    # faixa reservada e o peering) para o mesmo resultado.
    ip_configuration {
      ipv4_enabled = true
      ssl_mode     = "TRUSTED_CLIENT_CERTIFICATE_REQUIRED"
    }

    # O Query Insights da edição Enterprise não tem custo.
    insights_config {
      query_insights_enabled  = true
      query_string_length     = 1024
      record_application_tags = false
      record_client_address   = false
    }
  }

  lifecycle {
    prevent_destroy = true
  }

  depends_on = [google_project_service.sqladmin]
}

resource "google_sql_database" "soccer_hub" {
  name     = "soccer_hub"
  instance = google_sql_database_instance.main.name
  # Apagar o banco por engano no Terraform só o tira do state; os dados ficam.
  deletion_policy = "ABANDON"

  lifecycle {
    prevent_destroy = true
  }
}

# A senha é efêmera: gerada a cada plan, nunca vai para o state. Ela só é enviada (ao usuário e ao
# segredo, como argumento write-only) quando a `cloudsql_senha_versao` muda, e os dois recebem a
# mesma, no mesmo apply. Sem caracteres especiais: entra na URL sem precisar de escape.
ephemeral "random_password" "cloudsql" {
  length  = 40
  special = false
}

resource "google_sql_user" "soccer_hub" {
  name                = "soccer_hub" # o mesmo usuário da VM: o dump restaura sem trocar dono
  instance            = google_sql_database_instance.main.name
  password_wo         = ephemeral.random_password.cloudsql.result
  password_wo_version = local.cloudsql_senha_versao
  # O Postgres não remove um usuário dono de tabelas; o destroy só o tira do state.
  deletion_policy = "ABANDON"
}

# O DATABASE_URL do Cloud SQL num segredo próprio: o database-url da VM fica intacto para a volta.
# Diferente dos outros segredos (secrets.tf), o valor vem do Terraform, porque a senha nasce aqui;
# como argumento write-only, fica fora do state do mesmo jeito.
resource "google_secret_manager_secret" "database_url_cloudsql" {
  secret_id = "database-url-cloudsql"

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

resource "google_secret_manager_secret_version" "database_url_cloudsql" {
  secret = google_secret_manager_secret.database_url_cloudsql.id
  # Sem host na URL e o socket no parâmetro host: o psycopg conecta pelo arquivo
  # /cloudsql/<conexão>/.s.PGSQL.5432, que o Cloud Run cria ao montar o volume.
  secret_data_wo = join("", [
    "postgresql+psycopg://${google_sql_user.soccer_hub.name}:",
    ephemeral.random_password.cloudsql.result,
    "@/${google_sql_database.soccer_hub.name}",
    "?host=/cloudsql/${google_sql_database_instance.main.connection_name}",
  ])
  secret_data_wo_version = local.cloudsql_senha_versao
  # Na troca de senha, a versão nova nasce antes e a antiga é desativada, não apagada.
  deletion_policy = "DISABLE"

  lifecycle {
    create_before_destroy = true
  }
}

# A API e o job de migration (a mesma conta) conectam pelo conector do Cloud Run e leem a URL. O
# cloudsql.client só existe no projeto: não há permissão por instância no Cloud SQL.
resource "google_project_iam_member" "api_cloudsql" {
  project = local.project
  role    = "roles/cloudsql.client"
  member  = google_service_account.api.member
}

resource "google_secret_manager_secret_iam_member" "api_database_url_cloudsql" {
  secret_id = google_secret_manager_secret.database_url_cloudsql.id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.api.member
}

output "cloudsql_conexao" {
  description = "O nome de conexão da instância (cloud-sql-proxy e /cloudsql/<nome>)"
  value       = google_sql_database_instance.main.connection_name
}
