import { expect, test } from "@playwright/test";

test("entra com o Google, vê o próprio nome e sai", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Entrar com Google" }).click();

  // O provedor (aqui, o falso) aprova e devolve para o callback da API, que volta para a home.
  await expect(page).toHaveURL("/");
  await expect(page.getByText("Torcedor de Teste")).toBeVisible();
  const session = (await page.context().cookies()).find((c) => c.name === "soccer_hub_session");
  expect(session?.httpOnly).toBe(true);

  await page.getByRole("button", { name: "Sair" }).click();
  await expect(page.getByRole("link", { name: "Entrar com Google" })).toBeVisible();
});
