import { aderencia, fronteira } from "@soccer-hub/design-system/eslint";
import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";
import prettier from "eslint-config-prettier";

export default defineConfig([
  ...nextVitals,
  ...nextTypescript,
  prettier,
  globalIgnores([".next/**", ".next-e2e/**", "next-env.d.ts"]),
  // Nada de valor visual solto, e componente e ícone só pela biblioteca (DESIGN.md).
  ...aderencia(["src/**/*.{ts,tsx}"]),
  ...fronteira(["src/**/*.{ts,tsx}"]),
]);
