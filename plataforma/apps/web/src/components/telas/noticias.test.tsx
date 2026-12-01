import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { API, renderizar } from "@/test/futebol";
import { server } from "@/test/server";
import { TelaNoticias } from "./noticias";

const NOTICIA = {
  id: "1",
  titulo: "Palmeiras vence e segue na briga",
  resumo: null,
  url: "https://ge.globo.com/futebol/x",
  fonte: "ge.globo",
  publicada_em: "2026-10-19T03:00:00Z",
  idioma: "pt-BR",
  futebol: true,
};

function capturar() {
  const pedidos: URLSearchParams[] = [];
  server.use(
    http.get(`${API}/noticias`, ({ request }) => {
      pedidos.push(new URL(request.url).searchParams);
      return HttpResponse.json([NOTICIA]);
    }),
  );
  return pedidos;
}

it("mostra só as de futebol por padrão, e o filtro mantém o idioma", async () => {
  const pedidos = capturar();
  renderizar(<TelaNoticias idioma="pt-BR" />);
  expect(await screen.findByText(NOTICIA.titulo)).toBeInTheDocument();
  expect(pedidos[0]?.get("futebol")).toBe("true");
  expect(screen.getByRole("link", { name: "Futebol" })).toHaveAttribute("aria-current", "page");
  expect(screen.getByRole("link", { name: "Todos os esportes" })).toHaveAttribute(
    "href",
    "/noticias?idioma=pt-BR&esporte=todos",
  );
});

it("com todos os esportes, não filtra", async () => {
  const pedidos = capturar();
  renderizar(<TelaNoticias todas />);
  expect(
    await screen.findByRole("heading", { name: "Notícias de todos os esportes" }),
  ).toBeInTheDocument();
  expect(pedidos[0]?.has("futebol")).toBe(false);
  expect(screen.getByRole("link", { name: "Inglês" })).toHaveAttribute(
    "href",
    "/noticias?idioma=en-GB&esporte=todos",
  );
});
