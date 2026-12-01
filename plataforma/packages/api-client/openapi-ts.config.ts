import { defineConfig } from "@hey-api/openapi-ts";

// O openapi.json vem da própria API (apps/api/scripts/export_openapi.py), pelo script generate.
export default defineConfig({
  input: "openapi.json",
  output: "src/generated",
  plugins: [
    // Sem baseUrl: as chamadas saem relativas (/api/...), na mesma origem do web (ADR 0003).
    { name: "@hey-api/client-fetch", baseUrl: false },
    "@hey-api/sdk",
    "@tanstack/react-query",
  ],
});
