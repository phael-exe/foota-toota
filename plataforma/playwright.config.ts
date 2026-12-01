import { defineConfig, devices } from "@playwright/test";

const CI = Boolean(process.env.CI);

// Portas próprias do E2E, para não esbarrar no pnpm dev (3000 e 8000).
const WEB = "http://localhost:3100";
const API_PORT = "8100";
const GOOGLE = "http://127.0.0.1:9100";
const YOUTUBE_PORT = "9101";
const MCP_PORT = "8102";
const AGENTES_PORT = "8101";
// O e-mail do Google falso: o único liberado no chat do E2E.
const EMAIL_LIBERADO = "torcedor@example.com";

// Sobe um Google falso (o mesmo protocolo OIDC), um YouTube falso, a API, o MCP, os agentes com o LLM falso e o web
// em build de produção, e testa pelo navegador. O CI não tem conta Google nem chave da Anthropic; o
// código de login e o caminho inteiro do chat rodam mesmo assim.
export default defineConfig({
  testDir: "e2e",
  fullyParallel: false,
  forbidOnly: CI,
  retries: CI ? 1 : 0,
  workers: 1,
  reporter: CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: { baseURL: WEB, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      command: "uv run --locked --package soccer-hub-api python apps/api/tests/fake_google.py 9100",
      url: `${GOOGLE}/.well-known/openid-configuration`,
      reuseExistingServer: !CI,
    },
    {
      // A YouTube Data API v3 falsa: devolve sempre o mesmo vídeo, sem chave e sem cota.
      command: `uv run --locked --package soccer-hub-api python apps/api/tests/fake_youtube.py ${YOUTUBE_PORT}`,
      url: `http://127.0.0.1:${YOUTUBE_PORT}/health`,
      reuseExistingServer: !CI,
    },
    {
      command: "pnpm --filter @soccer-hub/api start",
      url: `http://localhost:${API_PORT}/api/health`,
      reuseExistingServer: !CI,
      timeout: 60_000,
      // O ambiente do processo vence os env/*.env e o .env pessoal (o dotenv não sobrescreve).
      env: {
        PORT: API_PORT,
        APP_URL: WEB,
        GOOGLE_DISCOVERY_URL: `${GOOGLE}/.well-known/openid-configuration`,
        GOOGLE_CLIENT_ID: "cliente-de-teste",
        GOOGLE_CLIENT_SECRET: "segredo-de-teste",
        CHAT_AGENTES_URL: `http://127.0.0.1:${AGENTES_PORT}`,
        CHAT_EMAILS_PERMITIDOS: EMAIL_LIBERADO,
        YOUTUBE_API_KEY: "chave-de-teste",
        YOUTUBE_API_URL: `http://127.0.0.1:${YOUTUBE_PORT}/youtube/v3`,
      },
    },
    {
      command: "pnpm --filter @soccer-hub/mcp start",
      url: `http://127.0.0.1:${MCP_PORT}/health`,
      reuseExistingServer: !CI,
      env: { MCP_PORT, MCP_API_URL: `http://127.0.0.1:${API_PORT}` },
    },
    {
      // O próprio serviço serve o LLM falso: o ChatAnthropic de verdade, sem gastar crédito.
      command: "pnpm --filter @soccer-hub/agents start",
      url: `http://127.0.0.1:${AGENTES_PORT}/health`,
      reuseExistingServer: !CI,
      env: {
        AGENTS_PORT: AGENTES_PORT,
        AGENTS_MCP_URL: `http://127.0.0.1:${MCP_PORT}/mcp`,
        AGENTS_LLM_URL: `http://127.0.0.1:${AGENTES_PORT}/llm-falso`,
        // Vazia vence a do .env pessoal: o E2E nunca fala com a Anthropic nem com a OpenAI.
        ANTHROPIC_API_KEY: "",
        OPENAI_API_KEY: "",
      },
    },
    {
      // Build de produção, como no deploy: o dev server esconderia erros que só o build mostra.
      command:
        "pnpm --filter @soccer-hub/web exec next build && pnpm --filter @soccer-hub/web exec next start --port 3100",
      url: WEB,
      reuseExistingServer: !CI,
      timeout: 180_000,
      env: { API_INTERNAL_URL: `http://localhost:${API_PORT}`, NEXT_DIST_DIR: ".next-e2e" },
    },
  ],
});
