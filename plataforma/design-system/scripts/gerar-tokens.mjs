// Gera tokens/tokens.css (variáveis --ds-*) e tokens/theme.css (ponte com o Tailwind v4)
// a partir do DESIGN.md da raiz. Com --check, só compara com os arquivos versionados e falha se
// divergirem: é assim que o lint garante que ninguém editou o CSS sem mudar o DESIGN.md.
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const pkg = join(dirname(fileURLToPath(import.meta.url)), "..");
const designPath = join(pkg, "..", "DESIGN.md");
const LIGHT = "-light";
const header =
  "/* Gerado de DESIGN.md por scripts/gerar-tokens.mjs. Não edite: mude o DESIGN.md e rode `pnpm generate`. */";

// O export oficial resolve os apelidos ({colors.x}) e valida o arquivo.
const bin = join(pkg, "node_modules", ".bin", "design.md");
const vars = execFileSync(bin, ["export", "--format", "css-vars", designPath], { encoding: "utf8" })
  .split("\n")
  .map((l) => l.match(/^\s*--([a-z0-9-]+):\s*(.+);$/))
  .filter(Boolean)
  .map(([, name, value]) => [name, value]);

const colors = new Map();
const other = [];
for (const [name, value] of vars) {
  if (name.startsWith("color-")) colors.set(name.slice("color-".length), value);
  else other.push([name.replace(/^rounded-/, "radius-"), value]);
}
const dark = [...colors].filter(([n]) => !n.endsWith(LIGHT));
const light = dark.map(([n, v]) => [n, colors.get(n + LIGHT) ?? v]);

// A tipografia não sai no export de variáveis: lê o bloco do front matter.
const front = readFileSync(designPath, "utf8").split(/^---$/m)[1];
const typo = {};
let cur = null;
let inTypo = false;
for (const line of front.split("\n")) {
  if (/^\S/.test(line)) inTypo = line.startsWith("typography:");
  else if (inTypo && /^ {2}\S/.test(line)) typo[(cur = line.trim().replace(/:$/, ""))] = {};
  else if (inTypo && cur && /^ {4}\S/.test(line)) {
    const [k, ...v] = line.trim().split(":");
    typo[cur][k] = v.join(":").trim().replace(/^"|"$/g, "");
  }
}

const block = (sel, entries, extra = "") =>
  `${sel} {\n${entries.map(([n, v]) => `  --ds-${n}: ${v};`).join("\n")}${extra}\n}`;
const typeVars = Object.entries(typo).flatMap(([n, s]) => [
  [`text-${n}`, s.fontSize],
  [`text-${n}-line-height`, s.lineHeight],
  [`text-${n}-weight`, s.fontWeight],
  ...(s.letterSpacing ? [[`text-${n}-tracking`, s.letterSpacing]] : []),
]);

const tokens = [
  header,
  "",
  "/* Tema escuro, o principal (é também o de quem não escolheu). */",
  block(':root,\n[data-theme="dark"]', dark, "\n  color-scheme: dark;"),
  "",
  block('[data-theme="light"]', light, "\n  color-scheme: light;"),
  "",
  "/* Raio, espaço e tipo não mudam com o tema. */",
  block(":root", [...other, ...typeVars]),
  "",
].join("\n");

// primary e on-primary são apelidos exigidos pelo formato DESIGN.md: o sistema usa accent e on-accent.
const system = dark
  .map(([n]) => n)
  .filter((n) => !n.startsWith("primary") && !n.startsWith("on-primary"));

const theme = [
  header,
  "",
  "/* Ponte entre os tokens e o Tailwind v4. Cores com @theme inline: o utilitário aponta para a",
  "   variável --ds-* do escopo em que é usado, e o tema troca por subárvore (data-theme). */",
  "",
  "@custom-variant dark (&:where([data-theme='dark'], [data-theme='dark'] *));",
  "",
  "/* As escalas padrão de cor, texto, raio, sombra e fonte saem: bg-red-500, text-sm, rounded-3xl e",
  "   shadow-md não geram CSS, e só os nomes do sistema existem. O ESLint aponta quem usar um deles. */",
  "@theme {",
  "  --color-*: initial;",
  "  --text-*: initial;",
  "  --radius-*: initial;",
  "  --shadow-*: initial;",
  "  --inset-shadow-*: initial;",
  "  --drop-shadow-*: initial;",
  "  --text-shadow-*: initial;",
  "  --font-*: initial;",
  "}",
  "",
  "@theme inline {",
  "  /* Tokens do sistema: bg-canvas, text-ink-muted, border-line, bg-accent... */",
  ...system.map((n) => `  --color-${n}: var(--ds-${n});`),
  "",
  "  /* Raios do sistema: rounded-sm, rounded-lg, rounded-pill... */",
  ...other.filter(([n]) => n.startsWith("radius-")).map(([n]) => `  --${n}: var(--ds-${n});`),
  "",
  "  /* Estilos de texto: text-display-xl, text-title, text-body-sm... */",
  ...Object.entries(typo).flatMap(([n, s]) => [
    `  --text-${n}: var(--ds-text-${n});`,
    `  --text-${n}--line-height: var(--ds-text-${n}-line-height);`,
    `  --text-${n}--font-weight: var(--ds-text-${n}-weight);`,
    ...(s.letterSpacing ? [`  --text-${n}--letter-spacing: var(--ds-text-${n}-tracking);`] : []),
  ]),
  "",
  "  /* A fonte vem do next/font (variável --font-jakarta, definida no layout do web). */",
  '  --font-sans: var(--font-jakarta), "Plus Jakarta Sans", ui-sans-serif, system-ui, sans-serif;',
  "}",
  "",
  "@layer base {",
  "  * {",
  "    border-color: var(--ds-line);",
  "    outline-color: color-mix(in srgb, var(--ds-focus-ring) 50%, transparent);",
  "  }",
  "  body {",
  "    background-color: var(--ds-canvas);",
  "    color: var(--ds-ink);",
  "  }",
  "}",
  "",
].join("\n");

// Os nomes de tipo e raio para o cn: sem eles, text-title passaria por cor e sumiria ao lado de text-ink.
const lista = (nome, itens) =>
  `export const ${nome} = [\n${itens.map((i) => `  "${i}",`).join("\n")}\n] as const;\n`;
const escalas = [
  "// Gerado de DESIGN.md por scripts/gerar-tokens.mjs. Não edite: mude o DESIGN.md e rode `pnpm generate`.",
  "",
  lista("TEXT_STYLES", Object.keys(typo)),
  lista(
    "RADII",
    other.filter(([n]) => n.startsWith("radius-")).map(([n]) => n.slice("radius-".length)),
  ),
].join("\n");

const out = {
  "tokens/tokens.css": tokens,
  "tokens/theme.css": theme,
  "src/lib/escalas.ts": escalas,
};
if (process.argv.includes("--check")) {
  const stale = Object.entries(out).filter(([f, s]) => readFileSync(join(pkg, f), "utf8") !== s);
  if (stale.length) {
    console.error(
      `Fora de sincronia com o DESIGN.md: ${stale.map(([f]) => f).join(", ")}. Rode \`pnpm generate\`.`,
    );
    process.exit(1);
  }
  console.log("tokens em sincronia com o DESIGN.md");
} else {
  for (const [f, s] of Object.entries(out)) writeFileSync(join(pkg, f), s);
  console.log(
    `${dark.length} cores, ${other.length} medidas, ${Object.keys(typo).length} estilos de texto`,
  );
}
