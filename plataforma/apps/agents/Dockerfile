# Imagem dos agentes. O contexto do build é a raiz do repositório (o uv.lock e os pacotes ficam lá):
# docker build -f apps/agents/Dockerfile .

FROM python:3.12-slim-bookworm AS build

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv

ENV UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /src

# Os manifestos de todos os membros do workspace: o uv confere o lock contra eles.
COPY pyproject.toml uv.lock .python-version ./
COPY apps/agents/pyproject.toml apps/agents/pyproject.toml
COPY apps/api/pyproject.toml apps/api/pyproject.toml
COPY apps/mcp/pyproject.toml apps/mcp/pyproject.toml
COPY packages/domain/pyproject.toml packages/domain/pyproject.toml
COPY packages/logs/pyproject.toml packages/logs/pyproject.toml
RUN uv sync --locked --package soccer-hub-agents --no-dev --no-install-workspace

COPY apps/agents apps/agents
COPY packages/logs packages/logs
RUN uv sync --locked --package soccer-hub-agents --no-dev --no-editable


FROM python:3.12-slim-bookworm

RUN useradd --create-home --uid 10001 agentes

COPY --from=build /opt/venv /opt/venv

ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    APP_ENV=prod \
    AGENTS_HOST=0.0.0.0 \
    AGENTS_PORT=8080

USER agentes
EXPOSE 8080

CMD ["python", "-m", "soccer_hub_agents"]
