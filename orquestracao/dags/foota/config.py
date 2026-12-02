"""Nomes dos recursos do GCP que os DAGs acionam ou checam."""

from __future__ import annotations

import os
from datetime import timedelta


# Os padrões repetem config/gcp.env, que os DAGs não leem; o
# tests/test_config_gcp.py falha se os dois divergirem
PROJETO = os.environ.get("GCP_PROJECT_ID") or "pdm-bia-505511"
REGIAO = "us-central1"

JOB_COLETOR = "foota-toota-coletor"
JOB_NOTICIAS = "foota-toota-news-job"
# Os resumos de uma linha do letreiro de notícias, logo depois da coleta
JOB_RESUMOS = "foota-toota-resumos"
JOB_BATCH = "foota-toota-batch"
JOB_STATS = "foota-toota-stats-job"
JOB_TREINO = "foota-toota-treino"
JOB_DATAFLOW = "foota-toota-partidas"
API = "modelo-api"

# O público tem só silver, gold e o manifesto; o bronze e os backups ficam no
# privado
BUCKET_PUBLICO = os.environ.get("GCS_BUCKET") or "foota-toota-505511"
BUCKET_BRONZE = os.environ.get("GCS_BUCKET_BRONZE") or "foota-toota-505511-raw"
BUCKET_STREAM = os.environ.get("STREAM_BUCKET") or "foota-toota-505511-stream"
TEMPLATE_DATAFLOW = f"gs://{BUCKET_STREAM}/dataflow/templates/partidas.json"
ASSINATURA_EVENTOS = f"projects/{PROJETO}/subscriptions/eventos-dataflow"

# Competições com modelo na API (modelo/api/config.py), pelo código do
# Football-Data.org: o league_id da silver e a tabela com o split do treino.
# O coletor ao vivo consulta estas (9 chamadas a cada 5 minutos, dentro das 10
# por minuto do plano gratuito), o replay só aceita estas e a janela do
# streaming olha os jogos delas
COMPETICOES = {
    "BSA": ("brasileirao_serie_a", "gold.match_training_brasileirao"),
    "PL": ("epl", "gold.match_training_epl"),
    "SA": ("serie_a", "gold.match_training_serie_a"),
    "PD": ("la_liga", "gold.match_training_la_liga"),
    "BL1": ("bundesliga", "gold.match_training_bundesliga"),
    "FL1": ("ligue_1", "gold.match_training_ligue_1"),
    "DED": ("eredivisie", "gold.match_training_eredivisie"),
    "PPL": ("primeira_liga", "gold.match_training_primeira_liga"),
    "ELC": ("championship", "gold.match_training_championship"),
}
COMPETICOES_AO_VIVO = tuple(COMPETICOES)
LIGAS_AO_VIVO = tuple(liga for liga, _ in COMPETICOES.values())
TABELA_SPLIT = {codigo: tabela for codigo, (_, tabela) in COMPETICOES.items()}

CONEXAO = "google_cloud_default"
LOG_ALERTAS = "foota-toota-alertas"
# Uma execução que falhou dentro da janela vira alerta, mesmo que outra já
# tenha passado depois
JANELA_FALHAS = timedelta(minutes=30)
# Evento de jogo agendado sem predição depois disso, com o Dataflow ligado
ATRASO_MAX_MIN = 10
# A API sobe do zero em ~24 s com min-instances=0
TIMEOUT_HEALTH_S = 60

# --- publicação para a plataforma (Smart Soccer Hub) ---
# A plataforma lê o bucket público por HTTPS e relê o _manifest.json a cada
# 30 minutos, na próxima requisição; troca os dados quando a versão muda
MANIFESTO_URL = (
    f"https://storage.googleapis.com/{BUCKET_PUBLICO}/_manifest.json"
)
PLATAFORMA_URL = os.environ.get(
    "PLATAFORMA_URL",
    "https://soccer-hub-web-259292887756.us-central1.run.app",
)
# Os arquivos que a plataforma carrega (o fonte.py dela): um que falte derruba
# a carga inteira
TABELAS_PLATAFORMA = (
    "silver/matches",
    "silver/teams",
    "silver/standings",
    "silver/news_articles",
    "silver/match_stats",
    "silver/match_odds",
    "silver/match_goals",
    "silver/match_tactics",
    "silver/match_weather",
    "gold/match_features_brasileirao",
    "gold/match_features_epl",
    "gold/predictions",
)
LOG_AVISOS = "foota-toota-avisos"
# Exportação diária: passou disso sem exportar, o bucket parou
EXPORTACAO_MAX = timedelta(hours=36)
# A recarga da plataforma (30 min) mais a subida de uma instância nova
ESPERA_PLATAFORMA = timedelta(minutes=60)
TIMEOUT_HTTP_S = 30

# --- ciclo do modelo (foota/modelo.py) ---
# O evento "o bucket público tem dados novos": o batch_diario o emite quando o
# manifesto muda de versão, e o monitoramento_modelo roda a partir dele
ATIVO_PUBLICACAO = f"gs://{BUCKET_PUBLICO}/_manifest.json"
# A API relê a gold e confere o alias do Registry a cada 600 s, na próxima
# requisição (RECARREGAR_SEGUNDOS); com um minuto de folga, toda instância que
# leu antes do evento já relê no primeiro pedido da repredição
RECARGA_API = timedelta(minutes=11)
# O retreino só roda sobre a gold da exportação do dia (o batch das 09:00)
GOLD_PARA_TREINO = timedelta(hours=12)
ESPERA_GOLD = timedelta(hours=3)
# Desempenho ao vivo: os últimos jogos encerrados que o campeão previu antes do
# início. Com menos que o mínimo não há evidência para julgar
DESEMPENHO_JOGOS = 100
DESEMPENHO_MINIMO = 50
# z de uma cauda a 1%: a log loss ao vivo acima do que o próprio modelo espera
DESEMPENHO_Z = 2.33
# Um retreino por desempenho por liga a cada 7 dias: reprovado, o campeão fica e
# a degradação continua, e retreinar todo dia sobre quase os mesmos dados não
# traria nada novo
RETREINO_INTERVALO = timedelta(days=7)
VARIAVEL_RETREINO = "foota_retreino_por_desempenho"
LOG_DESEMPENHO = "foota-toota-desempenho"
