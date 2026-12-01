import { expect, type Locator, type Page, test } from "@playwright/test";

// Fidelidade: cada componente da biblioteca, na vitrine /design-system, tem de sair com os mesmos
// estilos calculados da prévia de referência do Claude Design (design-system/reference/previas),
// nos dois temas. As duas usam os mesmos dados.
const PREVIAS = new URL("../design-system/reference/previas/", import.meta.url);

const PROPS = [
  "color",
  "backgroundColor",
  "backgroundImage",
  "borderTopColor",
  "borderTopWidth",
  "borderTopStyle",
  "borderBottomColor",
  "borderBottomWidth",
  "borderTopLeftRadius",
  "boxShadow",
  "fontSize",
  "fontWeight",
  "lineHeight",
  "letterSpacing",
  "textTransform",
  "textAlign",
  "paddingTop",
  "paddingRight",
  "paddingBottom",
  "paddingLeft",
  "columnGap",
  "rowGap",
  "display",
  "alignItems",
] as const;
type Prop = (typeof PROPS)[number] | "width" | "height" | "temTexto";
type Estilos = Partial<Record<Prop, string>>;

interface Parte {
  nome: string;
  /** O seletor na referência e o seletor na vitrine; os elementos se comparam na ordem. */
  ref: string;
  nosso: string;
  /** Mede também largura e altura (peças de tamanho fixo). */
  tamanho?: boolean;
  /** Diferença aceita de propósito, com o motivo em EXCECOES. */
  ignorar?: Prop[];
  /** Compara só estas propriedades. */
  apenas?: Prop[];
  /** Exceção só em alguns elementos (índice a partir de 0). */
  ignorarEm?: { indices: number[]; props: Prop[] };
}

interface Caso {
  /** O nome da prévia e da amostra na vitrine. */
  componente: string;
  partes: Parte[];
}

// As diferenças aceitas, todas de propósito:
// - raio: a referência usa 6px, 5px e 3px em peças pequenas, fora da escala; o sistema usa o
//   radius-xs (4px);
// - pontos da tabela em ink: o código da referência pede lm-strong, e a regra da célula vence por
//   especificidade; vale a intenção;
// - "#" e "Clube" alinhados à esquerda: a referência não define e cai no centro do navegador; o
//   DataTable dela alinha à esquerda;
// - a sigla do City em preto: o branco fica em 2,96:1 sobre o azul claro; o sistema escolhe a cor
//   legível.
const RAIO_FORA_DA_ESCALA: Prop[] = ["borderTopLeftRadius"];
// O selo herda a altura de linha de onde está (a célula, a página); com altura fixa e a sigla
// centralizada, ela não muda o desenho.
const ALTURA_DE_LINHA_HERDADA: Prop[] = ["lineHeight"];

const CASOS: Caso[] = [
  {
    componente: "Button",
    partes: [
      { nome: "botão", ref: ".lm-btn", nosso: "button", tamanho: true },
      { nome: "rótulo", ref: ".lm-btn > span", nosso: "button > span" },
      { nome: "ícone", ref: ".lm-btn > svg", nosso: "button > svg", tamanho: true },
    ],
  },
  {
    componente: "StatusChip",
    partes: [
      { nome: "chip", ref: ".lm-chip", nosso: ":scope > div > span", tamanho: true },
      { nome: "ponto", ref: ".lm-chip-dot", nosso: ":scope > div > span > span", tamanho: true },
    ],
  },
  {
    componente: "Alert",
    partes: [
      { nome: "caixa", ref: ".lm-alert", nosso: "[role=alert]" },
      { nome: "título", ref: ".lm-alert-title", nosso: "[role=alert] strong" },
      { nome: "texto", ref: ".lm-alert p", nosso: "[role=alert] p" },
      { nome: "ícone", ref: ".lm-alert-icon", nosso: "[role=alert] > svg", tamanho: true },
      { nome: "ação", ref: ".lm-alert .lm-btn", nosso: "[role=alert] button", tamanho: true },
      {
        nome: "rótulo da ação",
        ref: ".lm-alert .lm-btn > span",
        nosso: "[role=alert] button > span",
      },
    ],
  },
  {
    componente: "Notice",
    partes: [
      { nome: "caixa", ref: ".lm-notice", nosso: "[role=note]" },
      { nome: "ícone", ref: ".lm-notice > svg", nosso: "[role=note] > svg", tamanho: true },
      { nome: "texto", ref: ".lm-notice p", nosso: "[role=note] p" },
      { nome: "título", ref: ".lm-notice strong", nosso: "[role=note] strong" },
    ],
  },
  {
    componente: "Avatar",
    partes: [{ nome: "avatar", ref: ".lm-avatar", nosso: "[role=img]", tamanho: true }],
  },
  {
    componente: "Icon",
    partes: [
      { nome: "ícone", ref: "svg.lm-icon", nosso: "svg", tamanho: true },
      { nome: "nome", ref: ".caption", nosso: ".text-caption" },
    ],
  },
  {
    componente: "TeamBadge",
    partes: [
      {
        nome: "selo",
        ref: ".lm-badge",
        ignorar: ALTURA_DE_LINHA_HERDADA,
        nosso: "span.inline-grid",
        tamanho: true,
        ignorarEm: { indices: [3], props: ["color"] },
      },
      {
        nome: "escudo",
        ref: ".lm-badge-sh",
        nosso: "svg",
        tamanho: true,
      },
      {
        nome: "sigla do escudo",
        ref: ".lm-badge-tx",
        nosso: "svg text",
        // O texto do SVG não usa altura de linha.
        ignorar: ["lineHeight"],
        ignorarEm: { indices: [3], props: ["color"] },
      },
      { nome: "linha com o nome", ref: "span.lm-row", nosso: "span.gap-2\\.5" },
      { nome: "nome", ref: "span.lm-row > .title-sm", nosso: "span.gap-2\\.5 > .text-title-sm" },
    ],
  },
  {
    componente: "FormGuide",
    partes: [
      {
        nome: "resultado",
        ref: ".lm-form-i",
        nosso: "[role=img] > span",
        tamanho: true,
        ignorar: RAIO_FORA_DA_ESCALA,
      },
    ],
  },
  {
    componente: "PredictionBar",
    partes: [
      { nome: "título", ref: ".lm-ibars-t", nosso: "figcaption" },
      { nome: "rótulo", ref: ".lm-pred-l", nosso: "figure .w-27\\.5" },
      { nome: "barra", ref: ".lm-ibars-b", nosso: "figure .h-16.flex-none" },
      { nome: "valor", ref: ".lm-ibars-v", nosso: "figure .text-title.whitespace-nowrap" },
      {
        nome: "faixa",
        ref: ".lm-pred-strip > span",
        nosso: "[role=img] > div:first-child > span",
        ignorar: RAIO_FORA_DA_ESCALA,
      },
      {
        nome: "legenda",
        ref: ".lm-pred-legend > span > span",
        nosso: "[role=img] > div:last-child > span > span",
        ignorar: RAIO_FORA_DA_ESCALA,
      },
    ],
  },
  {
    componente: "MatchCard",
    partes: [
      { nome: "card", ref: ".lm-mc", nosso: "article" },
      { nome: "competição e chip", ref: ".lm-mc header > span", nosso: "article header > span" },
      { nome: "times", ref: ".lm-mc-teams", nosso: "article > div:nth-child(2)" },
      {
        nome: "lado",
        ref: ".lm-mc-teams > .lm-mc-side",
        nosso: "article > div:nth-child(2) > div:nth-child(odd)",
      },
      { nome: "meio", ref: ".lm-mc-mid", nosso: "article > div:nth-child(2) > div:nth-child(2)" },
      {
        nome: "selo",
        ref: ".lm-mc .lm-badge",
        ignorar: ALTURA_DE_LINHA_HERDADA,
        nosso: "article span.inline-grid",
        tamanho: true,
        ignorarEm: { indices: [3], props: ["color"] },
      },
      { nome: "horário", ref: ".lm-mc-mid .number", nosso: "article .text-number" },
      { nome: "placar", ref: ".lm-mc-score", nosso: "article .text-score" },
      {
        nome: "minuto e data",
        ref: ".lm-mc-mid .caption",
        nosso: "article > div:nth-child(2) > div:nth-child(2) .text-caption",
      },
      { nome: "nome do time", ref: ".lm-mc-side .title-sm", nosso: "article .wrap-anywhere" },
      { nome: "régua da predição", ref: ".lm-mc-pred", nosso: "article > div:last-child.border-t" },
    ],
  },
  {
    componente: "StandingsTable",
    partes: [
      { nome: "moldura", ref: ".lm-table-w", nosso: ":scope > div > div" },
      {
        nome: "cabeçalho",
        ref: ".lm-table th",
        nosso: "th",
        // A caixa; a fonte se mede na parte seguinte.
        ignorar: [
          "fontSize",
          "fontWeight",
          "lineHeight",
          "letterSpacing",
          "textTransform",
          "temTexto",
        ],
        ignorarEm: { indices: [0, 1], props: ["textAlign"] },
      },
      {
        // A sigla das colunas fica num abbr (o nome por extenso); a fonte se mede nele.
        nome: "texto do cabeçalho",
        ref: ".lm-table th",
        nosso: "th:not(:has(abbr)), th > abbr",
        apenas: ["color", "fontSize", "fontWeight", "lineHeight", "letterSpacing", "textTransform"],
      },
      {
        nome: "célula",
        ref: ".lm-table td",
        nosso: "td",
        // O fio da linha destacada tem caso próprio, no fim do arquivo.
        ignorar: ["boxShadow"],
        ignorarEm: { indices: [7, 16, 25, 34, 43, 52], props: ["color"] },
      },
      {
        nome: "posição",
        ref: ".lm-pos",
        nosso: "td:first-child > span:first-child",
        tamanho: true,
        ignorar: RAIO_FORA_DA_ESCALA,
      },
      { nome: "clube", ref: ".lm-table td span.lm-row", nosso: "td span.gap-2\\.5" },
      {
        nome: "selo",
        ref: ".lm-table .lm-badge",
        ignorar: ALTURA_DE_LINHA_HERDADA,
        nosso: "td span.gap-2\\.5 > span.inline-grid",
        tamanho: true,
        ignorarEm: { indices: [2], props: ["color"] },
      },
    ],
  },
  {
    componente: "Sidebar",
    partes: [
      {
        nome: "navegação",
        ref: ".lm-side",
        nosso: "nav[aria-label='Navegação principal']",
        tamanho: true,
      },
      { nome: "grupo", ref: ".lm-side-g", nosso: "nav p" },
      // O fio do item ativo é um ::before nosso, uma sombra na referência: confere a cor e o fundo.
      { nome: "item", ref: ".lm-side-i", nosso: "nav a", tamanho: true, ignorar: ["boxShadow"] },
      { nome: "contador", ref: ".lm-side-b", nosso: "nav a > span.rounded-pill", tamanho: true },
      { nome: "usuário", ref: ".lm-side-u", nosso: "nav > div:last-child" },
    ],
  },
  {
    componente: "PageHeader",
    partes: [
      { nome: "topo", ref: ".lm-page", nosso: "header" },
      { nome: "trilha", ref: ".lm-page nav span", nosso: "header nav span" },
      { nome: "título", ref: ".lm-page h1", nosso: "header h1" },
      { nome: "subtítulo", ref: ".lm-page h1 + p", nosso: "header h1 + p" },
      { nome: "botão", ref: ".lm-page .lm-btn", nosso: "header button", tamanho: true },
    ],
  },
  {
    componente: "InfoList",
    partes: [
      { nome: "painel", ref: ".lm-panel", nosso: "section" },
      { nome: "título", ref: ".lm-panel h3", nosso: "section h3" },
      { nome: "rótulo", ref: ".lm-info dt", nosso: "dl dt" },
      { nome: "valor", ref: ".lm-info dd", nosso: "dl dd" },
    ],
  },
  {
    componente: "FactorList",
    partes: [
      { nome: "cabeçalho", ref: "section > header > span", nosso: "section > header > span" },
      { nome: "linha", ref: ".lm-factor", nosso: "li" },
      {
        nome: "valores",
        ref: ".lm-factor > div:first-child > span",
        nosso: "li > div:first-child > span",
      },
      {
        nome: "barra",
        ref: ".lm-factor-side > span",
        nosso: "li > div:last-child > span > span",
        tamanho: true,
        ignorar: RAIO_FORA_DA_ESCALA,
      },
    ],
  },
  {
    componente: "DataTable",
    partes: [
      { nome: "moldura", ref: ".lm-table-w", nosso: "[role=region]" },
      { nome: "cabeçalho", ref: ".lm-table th", nosso: "th" },
      { nome: "célula", ref: ".lm-table td", nosso: "td" },
    ],
  },
  {
    // O nosso é o <select> nativo, com o chevron por cima: o espaço da seta fica no padding da
    // direita, e não num gap, como no botão da referência.
    componente: "Select",
    partes: [
      {
        nome: "seletor",
        ref: ".lm-select",
        nosso: "select",
        tamanho: true,
        apenas: [
          "color",
          "backgroundColor",
          "borderTopColor",
          "borderTopWidth",
          "borderTopLeftRadius",
          "fontSize",
          "fontWeight",
          "lineHeight",
          "paddingLeft",
          "height",
        ],
      },
    ],
  },
  {
    componente: "Tag",
    partes: [{ nome: "tag", ref: ".lm-tag", nosso: ":scope > div > span", tamanho: true }],
  },
  {
    componente: "HeadToHead",
    partes: [
      {
        nome: "número",
        ref: ".lm-band-c > span:first-child",
        nosso: "section > div > div > span:first-child",
      },
      { nome: "título", ref: ".lm-band-c .title-sm", nosso: "section > div > div .text-title-sm" },
      { nome: "jogo", ref: ".lm-plist-r", nosso: "ol > li" },
      { nome: "texto do jogo", ref: ".lm-plist-r > span", nosso: "ol > li > span" },
    ],
  },
  {
    componente: "SectionHeader",
    partes: [
      { nome: "cabeçalho", ref: ".lm-section", nosso: ":scope > div > header" },
      { nome: "rótulo", ref: ".lm-section .eyebrow", nosso: "header p:first-child" },
      { nome: "título", ref: ".lm-section h2", nosso: "header h2" },
      { nome: "descrição", ref: ".lm-section-d", nosso: "header > p" },
    ],
  },
  {
    componente: "InsightCard",
    partes: [
      { nome: "card", ref: ".lm-insight", nosso: ":scope > div > section" },
      { nome: "textos", ref: ".lm-insight p", nosso: ":scope > div > section p" },
    ],
  },
  {
    componente: "InsightBars",
    partes: [
      { nome: "título", ref: ".lm-ibars-t", nosso: "figcaption" },
      { nome: "barra", ref: ".lm-ibars-b", nosso: "figure .h-16", tamanho: true },
      { nome: "valor", ref: ".lm-ibars-v", nosso: "figure .text-title.whitespace-nowrap" },
    ],
  },
  {
    componente: "StatBand",
    partes: [
      { nome: "faixa", ref: ".lm-band", nosso: ":scope > div > div" },
      { nome: "célula", ref: ".lm-band-c", nosso: ":scope > div > div > div" },
      { nome: "textos", ref: ".lm-band-c span", nosso: ":scope > div > div > div span" },
    ],
  },
  {
    componente: "KpiCard",
    partes: [
      { nome: "card", ref: ".lm-kpi", nosso: "article" },
      {
        nome: "textos",
        ref: ".lm-kpi > span, .lm-kpi > div > span:first-child",
        nosso: "article > span, article > div > span:first-child",
      },
      {
        nome: "selo",
        ref: ".lm-kpi .lm-tile",
        nosso: "article .inset-ring-accent-line",
        tamanho: true,
      },
    ],
  },
  {
    componente: "GoalTimeline",
    partes: [
      { nome: "trilha", ref: ".lm-gt-track", nosso: "figure .h-19" },
      { nome: "gol", ref: ".lm-gt-chip", nosso: "figure .rounded-sm", tamanho: true },
      { nome: "autor", ref: ".lm-gt-name", nosso: "figure .text-ink-soft" },
      { nome: "time", ref: ".lm-gt-team", nosso: "figure > div > span:first-child" },
    ],
  },
  {
    componente: "MiniStat",
    partes: [
      { nome: "card", ref: ".lm-mini", nosso: ":scope > div > div > div" },
      {
        nome: "textos",
        ref: ".lm-mini > span > span",
        nosso: ":scope > div > div > div > span > span",
      },
    ],
  },
  {
    componente: "IconTile",
    partes: [{ nome: "selo", ref: ".lm-tile", nosso: ":scope > div > span", tamanho: true }],
  },
  {
    componente: "IconButton",
    // A referência deixa o padding do navegador no <button> (1px 6px); o tamanho é fixo e bate.
    partes: [
      {
        nome: "botão",
        ref: ".lm-iconbtn",
        nosso: "button",
        tamanho: true,
        ignorar: ["paddingTop", "paddingRight", "paddingBottom", "paddingLeft"],
      },
    ],
  },
  {
    componente: "Cell",
    partes: [
      { nome: "célula", ref: ".lm-pad > span", nosso: ":scope > div > span" },
      {
        nome: "textos",
        ref: ".lm-pad > span > span > span",
        nosso: ":scope > div > span > span > span",
      },
    ],
  },
];

async function medir(alvo: Locator, tamanho: boolean): Promise<Estilos[]> {
  return alvo.evaluateAll(
    (els, [props, comTamanho]) =>
      els.map((el) => {
        const s = getComputedStyle(el);
        const out: Record<string, string> = {};
        for (const p of props as string[])
          out[p] = s.getPropertyValue(p.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`));
        const r = el.getBoundingClientRect();
        if (comTamanho) {
          out.width = `${Math.round(r.width)}`;
          out.height = `${Math.round(r.height)}`;
        }
        // Raio que fecha o círculo (50% ou 999px) desenha a mesma coisa.
        if (parseFloat(out.borderTopLeftRadius!) >= Math.min(r.width, r.height) / 2 - 0.5)
          out.borderTopLeftRadius = "circular";
        out.temTexto = String(
          Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent!.trim()),
        );
        return out;
      }),
    [PROPS, tamanho] as const,
  );
}

// Mesma aparência, escrita diferente: o Tailwind compõe a sombra em camadas transparentes, e
// "letter-spacing: 0" sai como 0px onde a referência não define nada (normal).
function normalizar(e: Estilos, ignorar: Prop[] = [], manterFonte = false): Estilos {
  const out: Estilos = { ...e };
  for (const p of ignorar) delete out[p];
  if (out.boxShadow) {
    const camadas = out.boxShadow.split(/,(?![^(]*\))/).map((c) => c.trim());
    const visiveis = camadas.filter((c) => !/^rgba\(0, 0, 0, 0\)|^0px 0px 0px 0px/.test(c));
    out.boxShadow = visiveis.join(", ") || "none";
  }
  if (out.letterSpacing === "0px") out.letterSpacing = "normal";
  // "flex-end" e "end" alinham igual num grid.
  if (out.alignItems) out.alignItems = out.alignItems.replace(/^flex-/, "");
  // A fonte só conta onde o elemento desenha texto; num contêiner ela é herança da página.
  // A primeira parada do degradê em 0% é a mesma coisa que não escrevê-la.
  if (out.backgroundImage) out.backgroundImage = out.backgroundImage.replace(/\) 0%,/, "),");
  if (out.temTexto === "false" && !manterFonte)
    for (const p of [
      "fontSize",
      "fontWeight",
      "lineHeight",
      "letterSpacing",
      "textTransform",
    ] as const)
      delete out[p];
  // Borda de largura zero não aparece: a cor e o estilo dela não contam.
  for (const lado of ["Top", "Bottom"] as const) {
    if (out[`border${lado}Width`] === "0px") {
      delete out[`border${lado}Color`];
      if (lado === "Top") delete out.borderTopStyle;
    }
  }
  return out;
}

// Carrega todas as faces antes de medir: medir com a fonte reserva muda a largura do texto. A
// reserva do Next aponta para local("Arial"), que o Linux do CI não tem: essa falha é esperada.
async function carregarFontes(page: Page) {
  await page.evaluate(async () => {
    await Promise.allSettled([...document.fonts].map((f) => f.load()));
    await document.fonts.ready;
  });
}

async function abrirVitrine(page: Page) {
  await page.goto("/design-system");
  await carregarFontes(page);
}

for (const tema of ["dark", "light"] as const) {
  test.describe(`fidelidade ao design system, tema ${tema === "dark" ? "escuro" : "claro"}`, () => {
    for (const caso of CASOS) {
      test(caso.componente, async ({ page, browser }) => {
        await abrirVitrine(page);
        const amostra = page.locator(
          `main > [data-theme=${tema}] [data-amostra=${caso.componente}]`,
        );
        const ref = await browser.newPage();
        await ref.goto(new URL(`${caso.componente}.html?tema=${tema}`, PREVIAS).href);
        await carregarFontes(ref);

        for (const parte of caso.partes) {
          const nosso = await medir(amostra.locator(parte.nosso), parte.tamanho ?? false);
          const deles = await medir(ref.locator(parte.ref), parte.tamanho ?? false);
          expect(deles.length, `${parte.nome}: a referência tem elementos`).toBeGreaterThan(0);
          expect(nosso.length, `${parte.nome}: mesma quantidade`).toBe(deles.length);
          deles.forEach((r, i) => {
            const ignorar = [
              ...(parte.ignorar ?? []),
              ...(parte.ignorarEm?.indices.includes(i) ? parte.ignorarEm.props : []),
            ];
            const deUmLado = (e: Estilos) => {
              const n = normalizar(e, ignorar, parte.apenas !== undefined);
              return parte.apenas ? Object.fromEntries(parte.apenas.map((p) => [p, n[p]])) : n;
            };
            expect
              .soft(deUmLado(nosso[i]!), `${caso.componente} · ${parte.nome} #${i + 1}`)
              .toEqual(deUmLado(r));
          });
        }
        await ref.close();
      });
    }
  });
}

test("a vitrine troca o tema por subárvore: a derrota é vermelha nos dois temas", async ({
  page,
}) => {
  await abrirVitrine(page);
  const derrota = (tema: string) =>
    page
      .locator(`main > [data-theme=${tema}] [data-amostra=FormGuide] [role=img] > span`, {
        hasText: "D",
      })
      .first()
      .evaluate((el) => getComputedStyle(el).color);
  expect(await derrota("dark")).toBe("rgb(255, 59, 92)");
  expect(await derrota("light")).toBe("rgb(196, 0, 31)");
});

test("a linha destacada da classificação tem o fio limão de 3px à esquerda", async ({
  page,
  browser,
}) => {
  await abrirVitrine(page);
  for (const tema of ["dark", "light"] as const) {
    const ref = await browser.newPage();
    await ref.goto(new URL(`StandingsTable.html?tema=${tema}`, PREVIAS).href);
    const deles = await ref
      .locator(".lm-table-on td:first-child")
      .evaluate((el) => getComputedStyle(el).boxShadow);
    const nosso = await page
      .locator(
        `main > [data-theme=${tema}] [data-amostra=StandingsTable] tbody tr:nth-child(2) td:first-child`,
      )
      .evaluate((el) => {
        const s = getComputedStyle(el, "::before");
        return `${s.backgroundColor} ${s.width} ${s.position}`;
      });
    const cor = /^rgba?\([^)]*\)/.exec(deles)?.[0];
    expect(deles).toContain("3px 0px 0px 0px inset");
    expect(nosso).toBe(`${cor} 3px absolute`);
    await ref.close();
  }
});

test("o selo sem a cor do clube fica neutro e a sigla segue o tema", async ({ page }) => {
  await abrirVitrine(page);
  const sigla = (tema: string, alvo: string) =>
    page
      .locator(`main > [data-theme=${tema}] [data-amostra="TeamBadge sem cor"] ${alvo}`)
      .evaluate((el) => {
        const s = getComputedStyle(el);
        return el.tagName === "text" ? s.fill : s.color;
      });
  expect(await sigla("dark", "span.inline-grid")).toBe("rgb(244, 244, 244)");
  expect(await sigla("light", "span.inline-grid")).toBe("rgb(11, 11, 10)");
  expect(await sigla("light", "svg text")).toBe("rgb(11, 11, 10)");
});

test("a sigla do City é preta: o branco não passaria de 4,5:1 no azul claro", async ({ page }) => {
  await abrirVitrine(page);
  const city = page
    .locator("main > [data-theme=dark] [data-amostra=TeamBadge] span.inline-grid")
    .nth(3);
  await expect(city).toHaveText("MCI");
  expect(await city.evaluate((el) => getComputedStyle(el).color)).toBe("rgb(3, 3, 3)");
});
