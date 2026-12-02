# Imagem da API. O contexto do build é a raiz do repositório (o uv.lock e o packages/domain
# ficam lá): docker build -f apps/api/Dockerfile .

FROM python:3.12-slim-bookworm AS build

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv

# Usa o Python da imagem (o mesmo da etapa final) e compila os .pyc no build, não na subida.
ENV UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /src

# Só os manifestos primeiro: a camada das dependências fica em cache enquanto o lock não muda.
COPY pyproject.toml uv.lock .python-version ./
COPY apps/agents/pyproject.toml apps/agents/pyproject.toml
COPY apps/api/pyproject.toml apps/api/pyproject.toml
COPY apps/mcp/pyproject.toml apps/mcp/pyproject.toml
COPY packages/domain/pyproject.toml packages/domain/pyproject.toml
COPY packages/logs/pyproject.toml packages/logs/pyproject.toml
RUN uv sync --locked --package soccer-hub-api --no-dev --no-install-workspace

COPY apps/api apps/api
COPY packages/domain packages/domain
COPY packages/logs packages/logs
# --no-editable: o código vai instalado no venv, e a etapa final não precisa do código-fonte.
RUN uv sync --locked --package soccer-hub-api --no-dev --no-editable


FROM python:3.12-slim-bookworm

RUN useradd --create-home --uid 10001 api

COPY --from=build /opt/venv /opt/venv
# O Alembic lê as migrations do disco, então elas vão junto do alembic.ini.
# Sem --chown: o usuário do runtime só lê as migrations, não as reescreve.
COPY apps/api/alembic.ini /app/alembic.ini
COPY apps/api/migrations /app/migrations
# A amostra congelada do bucket: a reserva da subida quando o bucket falha (FUTEBOL_RESERVA).
COPY apps/api/amostra /app/amostra

ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    APP_ENV=prod \
    API_HOST=0.0.0.0

WORKDIR /app
USER api
EXPOSE 8000

# Migration antes de subir: serve ao local e a uma instância só. Com várias instâncias no Cloud
# Run, a migration vira um job separado.
CMD ["sh", "-c", "alembic upgrade head && exec python -m soccer_hub_api"]
