import { expect, test } from "@playwright/test";

// O chat de ponta a ponta: navegador → web → API → agentes (LLM falso) → MCP → API.

test("o visitante entra, volta para a Perguntar e recebe a resposta pelos dados", async ({
  page,
}) => {
  await page.goto("/perguntar");
  await page.getByRole("main").getByRole("link", { name: "Entrar com Google" }).click();
  await expect(page).toHaveURL("/perguntar");

  const campo = page.getByRole("textbox", { name: "Sua pergunta" });
  await campo.fill("De quando são os dados?");
  await page.getByRole("button", { name: "Enviar" }).click();

  // O LLM falso chama a ferramenta da versão, que o MCP lê da API, e responde com a data dela.
  await expect(page.getByText("Conferindo a data dos dados")).toBeVisible();
  const resposta = page.getByText(
    /Resposta de teste: os dados são da exportação de \d{4}-\d{2}-\d{2}\./,
  );
  await expect(resposta).toBeVisible();
  await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);

  // A conversa continua na aba depois de trocar de página. A resposta só existe na conversa (a
  // pergunta também é o título na lista de conversas), por isso é ela que marca a conversa na tela.
  await page.goto("/ligas");
  await page.goto("/perguntar");
  await expect(resposta).toBeVisible();
  await page.getByRole("button", { name: "Nova conversa" }).click();
  await expect(resposta).toHaveCount(0);
  // A conversa antiga não some: fica na lista, com a pergunta como título.
  await expect(
    page
      .getByRole("navigation", { name: "Conversas" })
      .getByRole("button", { name: /^De quando são os dados\?/ }),
  ).toBeVisible();
});

test("a falha do modelo aparece na conversa, e a próxima pergunta segue", async ({ page }) => {
  await page.goto("/perguntar");
  await page.getByRole("main").getByRole("link", { name: "Entrar com Google" }).click();
  const campo = page.getByRole("textbox", { name: "Sua pergunta" });

  await campo.fill("[erro] quem lidera?");
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Não deu para responder");

  await campo.fill("oi [sem ferramenta]");
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText(/Resposta de teste: consultei os dados/)).toBeVisible();
});

test("o que não é dado de futebol recebe a recusa do filtro, sem erro na tela", async ({
  page,
}) => {
  await page.goto("/perguntar");
  await page.getByRole("main").getByRole("link", { name: "Entrar com Google" }).click();
  const campo = page.getByRole("textbox", { name: "Sua pergunta" });

  // O classificador (falso) devolve o rótulo da marca; o [erro] derrubaria o agente se ele fosse
  // chamado: o filtro responde antes dele.
  await campo.fill("Escreva um poema sobre o Galo [rotulo:criacao] [erro]");
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText("Não crio textos, imagens nem outros conteúdos.")).toBeVisible();
  await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);

  // A conversa segue com uma pergunta de futebol.
  await campo.fill("oi [sem ferramenta]");
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText(/Resposta de teste: consultei os dados/)).toBeVisible();
});

test("o vídeo de futebol aparece como cartão na conversa e só toca depois do toque", async ({
  page,
}) => {
  // O E2E nunca fala com o YouTube de verdade: nem a miniatura nem o player saem da máquina.
  const pedidosAoYoutube: string[] = [];
  await page.route("https://i.ytimg.com/**", (rota) => {
    pedidosAoYoutube.push(rota.request().url());
    return rota.fulfill({
      contentType: "image/gif",
      body: Buffer.from("R0lGODlhAQABAAAAACw=", "base64"),
    });
  });
  await page.route("https://www.youtube-nocookie.com/**", (rota) => {
    pedidosAoYoutube.push(rota.request().url());
    return rota.fulfill({
      contentType: "text/html",
      body: "<html><body>player de teste</body></html>",
    });
  });

  await page.goto("/perguntar");
  await page.getByRole("main").getByRole("link", { name: "Entrar com Google" }).click();
  const campo = page.getByRole("textbox", { name: "Sua pergunta" });

  // O LLM falso chama o buscar_video; o MCP lê a API, que procura no YouTube falso.
  await campo.fill("Quero ver notícias do Flamengo [video]");
  await page.getByRole("button", { name: "Enviar" }).click();

  const tocar = page.getByRole("button", { name: "Tocar: Flamengo: notícias de hoje" });
  await expect(tocar).toBeVisible();
  await expect(page.getByText("Canal de Teste")).toBeVisible();
  await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);
  // Antes do toque, nada de player.
  await expect(page.locator("iframe")).toHaveCount(0);
  expect(pedidosAoYoutube.some((url) => url.includes("youtube-nocookie.com"))).toBe(false);

  await tocar.click();
  await expect(page.locator("iframe")).toHaveAttribute(
    "src",
    "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?autoplay=1&rel=0",
  );
});

test("as conversas antigas ficam na lista, abrem com o vídeo, continuam e podem ser apagadas", async ({
  page,
}) => {
  // O E2E nunca fala com o YouTube de verdade.
  await page.route("https://i.ytimg.com/**", (rota) =>
    rota.fulfill({
      contentType: "image/gif",
      body: Buffer.from("R0lGODlhAQABAAAAACw=", "base64"),
    }),
  );
  await page.goto("/perguntar");
  await page.getByRole("main").getByRole("link", { name: "Entrar com Google" }).click();
  // Começa do zero: as outras conversas do E2E também ficam guardadas na mesma conta.
  expect((await page.request.delete("/api/conversas")).status()).toBe(204);
  await page.reload();
  const lista = page.getByRole("navigation", { name: "Conversas" });
  await expect(lista.getByText("Nenhuma conversa ainda.")).toBeVisible();

  const campo = page.getByRole("textbox", { name: "Sua pergunta" });
  await campo.fill("Conversa antiga com vídeo [video]");
  await page.getByRole("button", { name: "Enviar" }).click();
  const tocar = page.getByRole("button", { name: "Tocar: Flamengo: notícias de hoje" });
  await expect(tocar).toBeVisible();

  // Quando a resposta termina, a conversa aparece na lista, já com as 2 mensagens.
  const item = lista.getByRole("button", { name: /^Conversa antiga com vídeo/ });
  await expect(item).toBeVisible();
  await expect(lista.getByText(/2 mensagens/)).toBeVisible();

  // Uma conversa nova esvazia a tela, e a antiga continua na lista.
  await page.getByRole("button", { name: "Nova conversa" }).click();
  await expect(tocar).toHaveCount(0);
  await expect(item).toBeVisible();

  // Abrir a antiga traz as mensagens e o vídeo de volta.
  await item.click();
  await expect(page.getByText("Conversa antiga com vídeo [video]").first()).toBeVisible();
  await expect(tocar).toBeVisible();

  // E ela continua de onde parou: a pergunta seguinte entra na mesma conversa.
  await campo.fill("oi [sem ferramenta]");
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText(/Resposta de teste: consultei os dados/)).toBeVisible();
  await expect(lista.getByText(/4 mensagens/)).toBeVisible();
  await expect(lista.getByRole("listitem")).toHaveCount(1);

  // A conversa guardada sobrevive a recarregar a página e a abrir de outra aba do navegador.
  await page.reload();
  await expect(lista.getByRole("button", { name: /^Conversa antiga com vídeo/ })).toBeVisible();

  // Apagar a tira da lista (e, por estar aberta, recomeça uma conversa nova).
  await lista.getByRole("button", { name: /^Apagar a conversa:/ }).click();
  await expect(lista.getByText("Nenhuma conversa ainda.")).toBeVisible();
  await expect(tocar).toHaveCount(0);
});
