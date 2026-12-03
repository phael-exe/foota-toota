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
  # O Claude dos agentes pelo Vertex AI (ADR 0019): a conta de serviço dos agentes autentica e o
  # GCP cobra, sem a chave da Anthropic. Fica `false` (a chave, o segredo anthropic-api-key) até os
  # modelos estarem habilitados no Model Garden, que pede aceitar os termos à mão; ligado antes
  # disso, o chat cai, porque a OpenAI de reserva também está desligada (`com_openai`).
  claude_pelo_vertex = false
  # "global" é a localização recomendada para o Claude no Vertex AI (a cota é a dela).
  vertex_regiao = "global"
  # A imagem de exemplo do Cloud Run: o serviço novo nasce com ela, e o primeiro deploy do CI troca.
  imagem_inicial = "us-docker.pkg.dev/cloudrun/container/hello"

  github_repository_id = "1421320674"
  github_owner_id      = "189178272"
  google_client_id     = "259292887756-2vbru9hd0kqds1lquplshspafmn027aa.apps.googleusercontent.com"

  # O foota-toota (phael-exe/smart-soccer-hub), que também publica a plataforma (ADR 0005).
  foota_repository_id = "1341887836"
  foota_owner_id      = "162762534"

  # O bucket público do time de dados, no projeto deles (ADR 0010).
  futebol_fonte = "https://storage.googleapis.com/foota-toota-505511"
  # Ligas fora do ar (ids separados por vírgula): mudar aqui e aplicar sobe uma revisão nova da API.
  futebol_ligas_ocultas = ""
}
