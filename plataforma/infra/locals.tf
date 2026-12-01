locals {
  project        = "smart-soccer-hub"
  project_number = "259292887756"
  region         = "us-central1"
  zone           = "us-central1-a"

  registry = "${local.region}-docker.pkg.dev/${local.project}/soccer-hub"
  web_url  = "https://soccer-hub-web-${local.project_number}.${local.region}.run.app"
  api_url  = "https://soccer-hub-api-${local.project_number}.${local.region}.run.app"
  # O chat (ADR 0011): os dois serviços privados, chamados com o ID token de quem pode.
  mcp_url     = "https://soccer-hub-mcp-${local.project_number}.${local.region}.run.app"
  agentes_url = "https://soccer-hub-agents-${local.project_number}.${local.region}.run.app"
  # A chave da OpenAI nos agentes (o fallback e a moderação). Desligada até o segredo ter valor.
  com_openai = false
  # A imagem de exemplo do Cloud Run: o serviço novo nasce com ela, e o primeiro deploy do CI troca.
  imagem_inicial = "us-docker.pkg.dev/cloudrun/container/hello"

  github_repository_id = "1421320674"
  github_owner_id      = "189178272"
  google_client_id     = "259292887756-2vbru9hd0kqds1lquplshspafmn027aa.apps.googleusercontent.com"

  # O bucket público do time de dados, no projeto deles (ADR 0010).
  futebol_fonte = "https://storage.googleapis.com/foota-toota-505511"
  # Ligas fora do ar (ids separados por vírgula): mudar aqui e aplicar sobe uma revisão nova da API.
  futebol_ligas_ocultas = ""
}
