import { expect, type Page, test } from "@playwright/test";

// As telas do protótipo, contra a API rodando com a amostra congelada (o "agora" é a exportação).

async function semErroDeCarga(page: Page) {
  await expect(page.getByText(/Não deu para carregar/)).toHaveCount(0);
}

test("a navegação lateral leva a cada seção e marca a atual", async ({ page }) => {
  await page.goto("/");
  const nav = page.getByRole("navigation", { name: "Navegação principal" });
  await nav.getByRole("link", { name: "Ligas" }).click();
  await expect(page).toHaveURL("/ligas");
  await expect(nav.getByRole("link", { name: "Ligas" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("heading", { level: 1, name: "Ligas" })).toBeVisible();
});

test("da Início ao jogo e do jogo ao time", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Próximos jogos/ })).toBeVisible();
  await page.getByRole("link", { name: "Ver partida" }).first().click();
  await expect(page).toHaveURL(/\/jogos\/[a-z_]+\/\d{4}-\d{2}-\d{2}\/.+-x-.+/);
  await expect(page.getByRole("region", { name: "Placar" })).toBeVisible();
  await semErroDeCarga(page);
  await page.getByRole("region", { name: "Placar" }).getByRole("link").first().click();
  await expect(page).toHaveURL(/\/times\//);
  await expect(page.getByRole("heading", { name: "Forma recente" })).toBeVisible();
  await semErroDeCarga(page);
});

test("o endereço que não existe diz que não encontrou, sem culpar a API", async ({ page }) => {
  await page.goto("/jogos/epl/2026-01-01/ninguem-x-nada");
  await expect(page.getByText(/Não encontramos o jogo/)).toBeVisible();
  await semErroDeCarga(page);
  await page.goto("/times/ninguem");
  await expect(page.getByText(/Não encontramos o time/)).toBeVisible();
  await page.goto("/jogos/epl/ontem/ninguem-x-nada");
  await expect(page.getByText(/Não encontramos esta página/)).toBeVisible();
});

test("a aba do navegador tem o nome da página", async ({ page }) => {
  await page.goto("/ligas");
  await expect(page).toHaveTitle("Ligas · Smart Soccer Hub");
  await page.goto("/ligas/brasileirao_serie_a");
  await expect(page).toHaveTitle(/^Brasileirão.* · Smart Soccer Hub$/);
});

test("da classificação ao time, e do confronto direto ao jogo", async ({ page }) => {
  await page.goto("/ligas/brasileirao_serie_a");
  const tabela = page.getByRole("table", { name: /Classificação/ });
  await tabela.getByRole("link").first().click();
  await expect(page).toHaveURL(/\/times\//);
  await expect(page.getByRole("heading", { name: "Forma recente" })).toBeVisible();
  await page.getByRole("region", { name: "Próximos jogos" }).getByRole("link").first().click();
  await expect(page).toHaveURL(/\/times\//);
  await semErroDeCarga(page);
});

test("o time com escudo mostra a imagem; o sem escudo, a sigla", async ({ page }) => {
  await page.goto("/ligas/epl");
  const tabela = page.getByRole("table", { name: /Classificação/ });
  // Ao lado do nome, o escudo fica fora do leitor de tela (alt vazio): a busca é pela linha.
  const escudo = tabela.getByRole("row", { name: /Arsenal/ }).locator("img");
  await expect(escudo).toHaveAttribute("src", /^https:\/\/crests\.football-data\.org\//);
  // A Escócia não tem escudo na fonte: o selo da sigla, sem imagem.
  await page.goto("/ligas/scottish_premiership");
  const escocia = page.getByRole("table", { name: /Classificação/ });
  await expect(escocia.getByRole("row").nth(1)).toBeVisible();
  await expect(escocia.locator("img")).toHaveCount(0);
});

test("a página de predições lista os próximos jogos, com links para os times", async ({ page }) => {
  await page.goto("/");
  await page
    .getByRole("navigation", { name: "Navegação principal" })
    .getByRole("link", { name: "Predições" })
    .click();
  await expect(page).toHaveURL("/predicoes");
  await expect(page.getByRole("heading", { level: 1, name: "Predições" })).toBeVisible();
  await expect(
    page.getByRole("note").filter({ hasText: "Do modelo do time de dados" }),
  ).toBeVisible();
  await expect(page.getByText(/[Ss]imulad/)).toHaveCount(0);
  const primeira = page.getByRole("main").getByRole("listitem").first();
  await primeira.getByRole("link").first().click();
  await expect(page).toHaveURL(/\/times\//);
  await semErroDeCarga(page);
});

test("a lateral recolhe, só com os ícones, e lembra a escolha", async ({ page }) => {
  await page.goto("/ligas");
  const nav = page.getByRole("navigation", { name: "Navegação principal" });
  await page.getByRole("button", { name: "Recolher o menu" }).click();
  await expect(nav.getByText("Partidas")).toHaveClass(/sr-only/);
  await page.reload();
  await expect(page.getByRole("button", { name: "Expandir o menu" })).toBeVisible();
  await page.getByRole("button", { name: "Expandir o menu" }).click();
  await expect(nav.getByText("Partidas")).not.toHaveClass(/sr-only/);
});

test("a liga tem a classificação, os jogos e as predições", async ({ page }) => {
  await page.goto("/ligas/brasileirao_serie_a");
  await expect(page.getByRole("table", { name: /Classificação/ })).toBeVisible();
  await expect(page.getByText("Libertadores")).toBeVisible();
  await page.getByRole("link", { name: "Jogos", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Próximos jogos" })).toBeVisible();
  await page.getByRole("main").getByRole("link", { name: "Predições", exact: true }).click();
  await expect(
    page.getByRole("main").getByRole("link", { name: "Ver partida" }).first(),
  ).toBeVisible();
  await semErroDeCarga(page);
});

test("a liga sem classificação oficial avisa que a tabela é calculada", async ({ page }) => {
  await page.goto("/ligas/scottish_premiership");
  await expect(
    page.getByRole("note").filter({ hasText: "Calculada pela plataforma" }),
  ).toBeVisible();
  await page.getByRole("main").getByRole("link", { name: "Predições", exact: true }).click();
  await expect(page.getByText("Sem predição nesta liga")).toBeVisible();
});

test("todas as ligas do bucket aparecem, com as zonas do ligas.toml", async ({ page }) => {
  await page.goto("/ligas");
  const ligas = page.getByRole("region", { name: "Ligas" });
  await expect(ligas.getByRole("link")).toHaveCount(12);
  await expect(ligas.getByRole("link", { name: /Serie A.*Itália/ })).toBeVisible();
  await ligas.getByRole("link", { name: /Champions League/ }).click();
  await expect(page).toHaveURL("/ligas/champions_league");
  await expect(page.getByText("1 temporada na fonte", { exact: false })).toBeVisible();
  await expect(page.getByText(/Oitavas de final/)).toBeVisible();
  await semErroDeCarga(page);
});

test("a temporada anterior da liga vem calculada dos jogos", async ({ page }) => {
  await page.goto("/ligas/epl?temporada=2025");
  await expect(page.getByRole("table", { name: "Classificação 2025/26" })).toBeVisible();
  await expect(page.getByRole("note").filter({ hasText: "Calculada" })).toBeVisible();
});

test("o jogo encerrado da Premier League mostra estatísticas e clima", async ({
  page,
  request,
}) => {
  // O clima é raro na temporada atual: pega um jogo de 2025/26 que tenha os dois blocos.
  const jogos = await (
    await request.get("/api/futebol/jogos?liga=epl&temporada=2025&limite=30")
  ).json();
  let id: string | undefined;
  for (const jogo of jogos) {
    const detalhe = await (await request.get(`/api/futebol/jogos/${jogo.id}`)).json();
    if (detalhe.clima && detalhe.estatisticas) {
      id = jogo.id;
      break;
    }
  }
  expect(id, "um jogo com clima e estatísticas na amostra").toBeDefined();
  await page.goto(`/jogos/${id}`);
  await expect(page.getByRole("heading", { name: "Estatísticas do jogo" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Clima na hora do jogo" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Escalação" })).toHaveCount(0);
});

test("o jogo de 2024 do Brasileirão mostra a escalação", async ({ page, request }) => {
  const jogos = await (
    await request.get("/api/futebol/jogos?liga=brasileirao_serie_a&temporada=2024&limite=1")
  ).json();
  await page.goto(`/jogos/${jogos[0].id}`);
  await expect(page.getByRole("heading", { name: "Escalação" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Estatísticas do jogo" })).toHaveCount(0);
});

test("o jogo da Serie A mostra a predição do modelo e o id dela", async ({ page, request }) => {
  const resposta = await request.get("/api/futebol/jogos?liga=serie_a&status=agendada&limite=50");
  const jogos: { id: string; predicao: { id: string | null } | null }[] = await resposta.json();
  const jogo = jogos.find((j) => j.predicao?.id);
  expect(jogo, "um jogo da Serie A com predição na amostra").toBeDefined();
  await page.goto(`/jogos/${jogo!.id}`);
  await expect(page.getByRole("heading", { name: "Predição" })).toBeVisible();
  await expect(page.getByText(/Modelo boosted_tree_serie_a, versão 1/)).toBeVisible();
  await expect(page.getByText(jogo!.predicao!.id!)).toBeVisible();
  await expect(page.getByRole("button", { name: "Copiar" })).toBeVisible();
  await semErroDeCarga(page);
});

test("as partidas do dia andam para o dia seguinte", async ({ page }) => {
  await page.goto("/partidas?data=2026-10-18");
  await expect(page.getByRole("heading", { level: 1, name: "Partidas" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Premier League" })).toBeVisible();
  await page.getByRole("link", { name: "Dia seguinte" }).click();
  await expect(page).toHaveURL("/partidas?data=2026-10-19");
});

test("as notícias filtram por idioma", async ({ page }) => {
  await page.goto("/noticias");
  await page.getByRole("link", { name: "Espanhol" }).click();
  await expect(page).toHaveURL("/noticias?idioma=es-ES");
  const idiomas = page.getByRole("article").getByText("es-ES");
  await expect(idiomas.first()).toBeVisible();
  await expect(page.getByRole("article").getByText("pt-BR")).toHaveCount(0);
});

test("as outras telas carregam: times, perguntar e sobre o modelo", async ({ page }) => {
  await page.goto("/times");
  await expect(page.getByRole("heading", { name: "Scottish Premiership" })).toBeVisible();
  await page.goto("/perguntar");
  await expect(page.getByText(/Entre para perguntar/)).toBeVisible();
  await expect(page.getByLabel("Sua pergunta")).toHaveCount(0);
  await page.goto("/sobre-o-modelo");
  await expect(page.getByText("53,4%").first()).toBeVisible();
});

test("o chat abre depois do login, com a pergunta que veio no endereço", async ({ page }) => {
  await page.goto("/perguntar");
  await page.getByRole("main").getByRole("link", { name: "Entrar com Google" }).click();
  await expect(page).toHaveURL("/perguntar");
  await page.goto("/perguntar?pergunta=Como%20est%C3%A1%20a%20tabela%3F");
  await expect(page.getByLabel("Sua pergunta")).toHaveValue("Como está a tabela?");
});

test.describe("no celular", () => {
  test.use({ viewport: { width: 375, height: 812 } });

  test("a navegação vira a barra de baixo e as telas cabem na largura", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("navigation", { name: "Navegação principal" })).toBeHidden();
    const barra = page.getByRole("navigation", { name: "Navegação" });
    await expect(barra).toBeVisible();
    await barra.getByRole("link", { name: "Ligas" }).click();
    await expect(page).toHaveURL("/ligas");
    for (const caminho of [
      "/",
      "/ligas/brasileirao_serie_a",
      "/jogos/epl/2026-10-10/arsenal-x-leeds-united",
    ]) {
      await page.goto(caminho);
      await page.waitForLoadState("networkidle");
      const largura = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(largura, `${caminho} rola na horizontal`).toBeLessThanOrEqual(375);
    }
  });
});
