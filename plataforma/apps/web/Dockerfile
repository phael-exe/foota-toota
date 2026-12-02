# Imagem do web. O contexto do build é a raiz do repositório (o lockfile e os pacotes do
# workspace ficam lá): docker build -f apps/web/Dockerfile --build-arg API_INTERNAL_URL=... .

FROM node:24.23.0-bookworm-slim AS build

RUN npm install -g pnpm@12.25.1
ENV NEXT_TELEMETRY_DISABLED=1

WORKDIR /src

# Só os manifestos primeiro: a camada das dependências fica em cache enquanto o lock não muda.
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/package.json
COPY packages/api-client/package.json packages/api-client/package.json
COPY packages/config/package.json packages/config/package.json
COPY design-system/package.json design-system/package.json
RUN pnpm install --frozen-lockfile --filter @soccer-hub/web...

COPY apps/web apps/web
COPY packages/api-client packages/api-client
COPY packages/config packages/config
COPY design-system design-system

# O rewrite de /api/* é gravado no build: a imagem vale para o endereço da API deste ambiente.
ARG API_INTERNAL_URL
ENV API_INTERNAL_URL=${API_INTERNAL_URL}
RUN pnpm --filter @soccer-hub/web exec next build


FROM node:24.23.0-bookworm-slim

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000

WORKDIR /app

# O standalone traz o servidor e só as dependências que ele usa; os estáticos vão à parte.
COPY --from=build /src/apps/web/.next/standalone ./
COPY --from=build /src/apps/web/.next/static ./apps/web/.next/static

USER node
EXPOSE 3000

CMD ["node", "apps/web/server.js"]
