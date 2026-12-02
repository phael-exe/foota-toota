import { screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { API, ARSENAL, comConta, renderizar } from "@/test/futebol";
import { server } from "@/test/server";
import { FaixaDeNoticias } from "./faixa-de-noticias";

const RESUMIDA = {
  id: "1",
  titulo: "Arsenal vence o Leeds e segue na ponta da Premier League",
  resumo: null,
  resumo_ticker: "Arsenal bate o Leeds por 2 – 1 e segue líder.",
  url: "https://example.com/arsenal",
  fonte: "guardian",
  publicada_em: "2026-10-19T03:00:00Z",
  idioma: "en-GB",
  futebol: true,
};

const SEM_RESUMO = {
  ...RESUMIDA,
  id: "2",
  titulo: "Palmeiras vence e segue na briga",
  resumo_ticker: null,
  url: "https://ge.globo.com/futebol/x",
  fonte: "ge.globo",
};

/** Responde o ticker com a lista dada e guarda os parâmetros de cada pedido. */
function ticker(resposta: unknown[] | "erro") {
  const pedidos: URLSearchParams[] = [];
  server.use(
    http.get(`${API}/noticias/ticker`, ({ request }) => {
      pedidos.push(new URL(request.url).searchParams);
      return resposta === "erro"
        ? HttpResponse.json({ detail: "falhou" }, { status: 500 })
        : HttpResponse.json(resposta);
    }),
  );
  return pedidos;
}

it("o visitante vê as gerais: o resumo da faixa, ou o título, com a fonte e o link", async () => {
  comConta();
  const pedidos = ticker([RESUMIDA, SEM_RESUMO]);
  renderizar(<FaixaDeNoticias />);
  const faixa = await screen.findByRole("region", { name: "Notícias" });
  expect(pedidos).toHaveLength(1);
  expect(pedidos[0]?.get("limite")).toBe("10");
  expect(pedidos[0]?.has("time_id")).toBe(false);

  // A cópia que fecha a volta fica fora da árvore de acessibilidade: cada link aparece uma vez.
  const links = within(faixa).getAllByRole("link");
  expect(links).toHaveLength(2);
  expect(links[0]).toHaveAccessibleName(`${RESUMIDA.resumo_ticker} (abre em outra aba)`);
  expect(links[0]).toHaveAttribute("href", RESUMIDA.url);
  expect(links[0]).toHaveAttribute("target", "_blank");
  expect(links[1]).toHaveAccessibleName(`${SEM_RESUMO.titulo} (abre em outra aba)`);
  expect(within(faixa).getAllByText("ge.globo")[0]).toBeInTheDocument();
  expect(within(faixa).queryByText(RESUMIDA.titulo)).not.toBeInTheDocument();
});

it("a cópia visual não entra no Tab nem no leitor de tela", async () => {
  comConta();
  ticker([RESUMIDA]);
  renderizar(<FaixaDeNoticias />);
  const faixa = await screen.findByRole("region", { name: "Notícias" });
  const listas = faixa.querySelectorAll("ul");
  expect(listas).toHaveLength(2);
  expect(listas[0]).not.toHaveAttribute("aria-hidden");
  expect(listas[1]).toHaveAttribute("aria-hidden", "true");
  for (const link of listas[1]!.querySelectorAll("a")) {
    expect(link).toHaveAttribute("tabindex", "-1");
  }
});

it("quem tem time do coração pede as do time primeiro", async () => {
  comConta(ARSENAL);
  const pedidos = ticker([RESUMIDA]);
  renderizar(<FaixaDeNoticias />);
  await screen.findByRole("region", { name: "Notícias" });
  // Um pedido só, já com o time: a faixa espera a conta antes de pedir.
  expect(pedidos).toHaveLength(1);
  expect(pedidos[0]?.get("time_id")).toBe("arsenal");
});

it.each([
  ["sem notícias", [] as unknown[]],
  ["com a API fora do ar", "erro" as const],
])("%s, a faixa não aparece", async (_, resposta) => {
  comConta();
  const pedidos = ticker(resposta);
  const { container } = renderizar(<FaixaDeNoticias />);
  await waitFor(() => expect(pedidos).toHaveLength(1));
  // Dá tempo da resposta chegar e ser desenhada.
  await new Promise((pronto) => setTimeout(pronto, 50));
  expect(screen.queryByRole("region")).not.toBeInTheDocument();
  expect(container).toBeEmptyDOMElement();
});
