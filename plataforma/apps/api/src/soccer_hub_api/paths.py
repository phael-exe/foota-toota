# Todas as rotas ficam sob /api: o mesmo caminho no local, no rewrite do web e no Cloud Run.
# Cada router declara o prefixo completo no próprio APIRouter, e não no include_router: o FastAPI
# só grava no scope a rota com o caminho do router, e o log de acesso lê o template de lá.
API_PREFIX = "/api"
