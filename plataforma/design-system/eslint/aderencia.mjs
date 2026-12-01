// Regras que mantêm o código dentro do design system (DESIGN.md). Valem para a biblioteca e para as
// telas do web. As escalas padrão do Tailwind já não geram CSS (theme.css); aqui o erro aparece no
// editor em vez de virar um elemento sem estilo. São rígidas de propósito: um texto legítimo que
// pareça valor solto leva eslint-disable-next-line com o motivo.

const PALETA_PADRAO = [
  "slate|gray|zinc|neutral|stone|taupe|olive|mist|mauve",
  "red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose",
  "white|black",
].join("|");
const UTILITARIO_DE_COR =
  "bg|text|border(?:-[trblxyse])?|ring|inset-ring|outline|fill|stroke|from|via|to|divide|decoration|caret|placeholder|accent|shadow|inset-shadow|drop-shadow|text-shadow";
// Início de classe: começo, espaço ou variante (hover:), com o ! de importância opcional.
const INICIO = "(?:^|[\\s:])!?";
const FIM = "(?:\\/\\d+)?!?(?=$|[\\s\"'`])";
const CORES_DE_FUNCAO = "rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix";

const literal = (padrao, message) => [
  { selector: `Literal[value=/${padrao}/]`, message },
  { selector: `TemplateElement[value.raw=/${padrao}/]`, message },
];

const MSG = {
  cor: "Cor solta: use um token (bg-surface, text-ink-muted) ou var(--ds-*).",
  medida: "Medida solta: use a escala do Tailwind (h-5.5, gap-3) ou um raio do sistema.",
  paleta: "Cor da paleta padrão do Tailwind: ela não existe aqui. Use as cores do DESIGN.md.",
  texto:
    "Tamanho de texto padrão do Tailwind: use os estilos do sistema (text-body-sm, text-title...).",
  raio: "Raio ou sombra fora do sistema: use rounded-xs…2xl ou rounded-pill; profundidade é linha, não sombra.",
  arbitrario:
    "Valor arbitrário com cor, medida ou variável fora do sistema: use um token ou a escala.",
  fonte: "A fonte e o peso são os do sistema (font-sans, font-semibold): não troque por estilo.",
};

// Propriedades de style em que número ou texto literal é valor solto. Valor calculado de uma prop
// (o tamanho do selo, por exemplo) é expressão, não literal, e passa.
const STYLE_MEDIDA =
  "^(?:width|height|minWidth|minHeight|maxWidth|maxHeight|margin\\w*|padding\\w*|gap|rowGap|columnGap|top|right|bottom|left|inset|fontSize|lineHeight|letterSpacing|borderRadius|borderWidth)$";
const STYLE_COR =
  "^(?:color|background|backgroundColor|borderColor|outlineColor|fill|stroke|boxShadow|textShadow)$";
// Só o atributo style do JSX: dado com as mesmas chaves (os ícones, uma amostra) não é estilo.
const NO_STYLE = 'JSXAttribute[name.name="style"]';
const COR_LIVRE = "^(?:var\\(--ds-[a-z0-9-]+\\)|currentColor|transparent|inherit|none)$";

const VALOR_SOLTO = [
  ...literal("#[0-9a-fA-F]{3,8}\\b", MSG.cor),
  ...literal(`\\b(?:${CORES_DE_FUNCAO})\\(`, MSG.cor),
  ...literal("\\b\\d+(?:\\.\\d+)?(?:px|rem|vw|vh)\\b", MSG.medida),
  // A medida que vem depois de uma expressão: `h-[${n}px]`.
  { selector: "TemplateElement[value.raw=/^(?:px|rem|vw|vh)\\b/]", message: MSG.medida },
  ...literal(
    `${INICIO}(?:${UTILITARIO_DE_COR})-(?:${PALETA_PADRAO})(?:-\\d{2,3})?${FIM}`,
    MSG.paleta,
  ),
  ...literal(`${INICIO}text-(?:xs|sm|base|lg|[2-9]?xl)${FIM}`, MSG.texto),
  ...literal(
    `${INICIO}(?:rounded(?:-[trblse]{1,2})?-(?:3xl|4xl|full)|(?:inset-|drop-|text-)?shadow-(?:2xs|xs|sm|md|lg|xl|2xl)|rounded|shadow|drop-shadow)${FIM}`,
    MSG.raio,
  ),
  ...literal(
    `-\\[[^\\]]*(?:#|(?:${CORES_DE_FUNCAO})\\(|\\d(?:px|rem|vw|vh)\\b|var\\(--(?!ds-|spacing))`,
    MSG.arbitrario,
  ),
  ...literal(`${INICIO}font-\\[`, MSG.fonte),
  // A variável no atalho do Tailwind 4: bg-(--x).
  ...literal("-\\(--(?!ds-|spacing)", MSG.arbitrario),
  { selector: "Property[key.name=/^(?:fontFamily|fontWeight)$/]", message: MSG.fonte },
  { selector: "Property[key.value=/^(?:fontFamily|fontWeight)$/]", message: MSG.fonte },
  {
    selector: `${NO_STYLE} Property[key.name=/${STYLE_MEDIDA}/] > Literal.value`,
    message: MSG.medida,
  },
  {
    selector: `${NO_STYLE} Property[key.name=/${STYLE_COR}/] > Literal.value[value!=/${COR_LIVRE}/]`,
    message: MSG.cor,
  },
  {
    selector: `JSXAttribute[name.name=/^(?:fill|stroke|color)$/] > Literal[value!=/${COR_LIVRE}/]`,
    message: MSG.cor,
  },
];

/** As regras de aderência, para os arquivos indicados. */
export function aderencia(files) {
  return [
    {
      files,
      // O teste compara a cor calculada ("rgb(...)"): é medição, não estilo.
      ignores: ["**/*.test.{ts,tsx}"],
      rules: { "no-restricted-syntax": ["error", ...VALOR_SOLTO] },
    },
  ];
}

const ICONES = {
  group: ["lucide-react", "lucide-react/*", "react-icons", "react-icons/*"],
  message: 'Ícone vem do sistema: <Icon name="..." /> de @soccer-hub/design-system.',
};

/** Ícones só do sistema. Vale para a biblioteca e para as telas. */
export function iconesDoSistema(files) {
  return [{ files, rules: { "no-restricted-imports": ["error", { patterns: [ICONES] }] } }];
}

/** Para as telas: ícones do sistema e a biblioteca só pelo ponto de entrada. */
export function fronteira(files) {
  return [
    {
      files,
      rules: {
        "no-restricted-imports": [
          "error",
          {
            patterns: [
              ICONES,
              {
                group: [
                  "@soccer-hub/design-system/src",
                  "@soccer-hub/design-system/src/*",
                  "**/design-system/src",
                  "**/design-system/src/*",
                ],
                message: "Importe de @soccer-hub/design-system, nunca de um arquivo interno.",
              },
            ],
          },
        ],
      },
    },
  ];
}
