import { expect, type Page, test } from "@playwright/test";

// O time do coração, de ponta a ponta: o login é pelo Google falso que o Playwright sobe.
async function entrar(page: Page) {
  await page.goto("/");
  await page.getByRole("link", { name: "Entrar com Google" }).click();
  await expect(page.getByRole("navigation", { name: "Navegação principal" })).toContainText(
    "Torcedor de Teste",
  );
}

test("escolhe o time na página dele e ele aparece na aba, na Início e na tabela", async ({
  page,
}) => {
  await entrar(page);
  await page.goto("/times/flamengo");
  await page.getByRole("button", { name: "Definir como meu time" }).click();
  await expect(page.getByText("Seu time", { exact: true })).toBeVisible();

  const nav = page.getByRole("navigation", { name: "Navegação principal" });
  await expect(nav.getByText("Torce para o Flamengo")).toBeVisible();
  await nav.getByRole("link", { name: "Meu time" }).click();
  await expect(page).toHaveURL("/meu-time");
  await expect(page.getByRole("heading", { level: 1, name: "Flamengo" })).toBeVisible();
  await expect(page.getByRole("table")).toBeVisible();

  await page.goto("/");
  await expect(page.getByRole("region", { name: "Seu time" })).toContainText("Flamengo");

  // Limpa para o próximo teste começar sem time.
  await page.goto("/times/flamengo");
  await page.getByRole("button", { name: "Deixar de ser meu time" }).click();
  await expect(page.getByRole("button", { name: "Definir como meu time" })).toBeVisible();
});

test("sem time, a aba escolhe pela liga e pelo time", async ({ page }) => {
  await entrar(page);
  await page.goto("/meu-time");
  await page.getByRole("combobox", { name: "Liga" }).selectOption("epl");
  await page.getByRole("combobox", { name: "Time" }).selectOption("arsenal");
  await page.getByRole("button", { name: "Escolher" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Arsenal" })).toBeVisible();
  await page.getByRole("button", { name: "Trocar time" }).click();
  await expect(page.getByRole("heading", { name: "Trocar o seu time" })).toBeVisible();
});

test.describe("no celular", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("o avatar no topo abre a conta, com o entrar", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: "Conta" }).click();
    await expect(page.getByRole("link", { name: "Entrar com Google" })).toBeVisible();
  });
});
