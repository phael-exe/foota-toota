import { expect, test } from "@playwright/test";

test("a home carrega os dados pela API e avisa que é uma amostra", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1, name: "Início" })).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "Dados de amostra" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Últimos resultados" })).toBeVisible();
});

test("o web repassa /api para a API", async ({ request }) => {
  const response = await request.get("/api/health");
  expect(response.status()).toBe(200);
  expect(await response.json()).toEqual({ status: "ok", database: "ok" });
});

test("a política de privacidade é pública e tem link na home", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Política de Privacidade" }).click();
  await expect(page).toHaveURL("/privacidade");
  await expect(page.getByRole("heading", { name: "Política de Privacidade" })).toBeVisible();
  await expect(page.getByText("Quais dados guardamos")).toBeVisible();
});

test("as páginas saem com os cabeçalhos de segurança e sem anunciar o Next", async ({
  request,
}) => {
  const headers = (await request.get("/")).headers();
  expect(headers["x-frame-options"]).toBe("DENY");
  expect(headers["x-content-type-options"]).toBe("nosniff");
  expect(headers["referrer-policy"]).toBe("strict-origin-when-cross-origin");
  expect(headers["x-powered-by"]).toBeUndefined();
});

test("a home declara o ícone do site", async ({ page, request }) => {
  await page.goto("/");
  const href = await page.locator('link[rel="icon"]').first().getAttribute("href");
  expect(href).toBeTruthy();
  expect((await request.get(href!)).status()).toBe(200);
});

test("o botão de entrar tem fundo próprio, diferente do texto", async ({ page }) => {
  await page.goto("/");
  const cores = await page.getByRole("link", { name: "Entrar com Google" }).evaluate((el) => {
    const s = getComputedStyle(el);
    return { fundo: s.backgroundColor, texto: s.color };
  });
  // Um papel do tema sem cor deixa o fundo transparente, e o texto some contra a página.
  expect(cores.fundo).not.toBe("rgba(0, 0, 0, 0)");
  expect(cores.fundo).not.toBe(cores.texto);
});
