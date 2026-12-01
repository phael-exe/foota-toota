import { fileURLToPath } from "node:url";
import type { NextConfig } from "next";
import { parseEnv } from "./src/env";

// Variável ausente ou inválida derruba o next dev e o next build com a lista do que está errado.
const { API_INTERNAL_URL } = parseEnv(process.env);

const nextConfig: NextConfig = {
  // Imagem enxuta: o build gera um servidor Node autocontido em .next/standalone.
  output: "standalone",
  // O E2E builda numa pasta própria, para não sobrescrever o build local (que aponta para a API do
  // pnpm dev).
  distDir: process.env.NEXT_DIST_DIR ?? ".next",
  // A raiz do monorepo: o standalone precisa levar os pacotes do workspace (api-client).
  outputFileTracingRoot: fileURLToPath(new URL("../..", import.meta.url)),
  // O cliente da API e o design system são publicados como TypeScript dentro do monorepo.
  transpilePackages: ["@soccer-hub/api-client", "@soccer-hub/design-system"],
  // O chat vai usar SSE: compressão no meio do caminho seguraria os eventos até o fim do stream.
  compress: false,
  poweredByHeader: false,
  experimental: {
    // O rewrite derruba conexões sem dados em 30 s por padrão; o stream do chat pode ficar mais.
    proxyTimeout: 120_000,
  },
  // Sem iframe de outro site (clickjacking), sem adivinhar tipo de arquivo e sem vazar o caminho.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
  // Mesma origem: o navegador só fala com o web, que repassa /api/* para a API (ADR 0003).
  // O destino é lido no build: a imagem é construída para o endereço da API do ambiente.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_INTERNAL_URL}/api/:path*` }];
  },
};

export default nextConfig;
