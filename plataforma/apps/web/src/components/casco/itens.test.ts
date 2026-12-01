import { ativo } from "./itens";

it("marca a seção da página", () => {
  expect(ativo("/", "/")).toBe(true);
  expect(ativo("/", "/ligas")).toBe(false);
  expect(ativo("/ligas", "/ligas/epl")).toBe(true);
  expect(ativo("/partidas", "/jogos/epl/2026-10-19/arsenal-x-chelsea")).toBe(true);
  expect(ativo("/times", "/times/arsenal")).toBe(true);
  expect(ativo("/times", "/timesx")).toBe(false);
});
