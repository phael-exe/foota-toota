import { baseConfig } from "@soccer-hub/config/eslint";
import { defineConfig, globalIgnores } from "eslint/config";
import { aderencia, iconesDoSistema } from "./eslint/aderencia.mjs";

export default defineConfig([
  globalIgnores(["reference/**", "tokens/**"]),
  ...baseConfig,
  ...aderencia(["src/**/*.{ts,tsx}"]),
  ...iconesDoSistema(["src/**/*.{ts,tsx}"]),
]);
