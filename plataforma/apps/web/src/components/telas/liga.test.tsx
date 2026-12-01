import { screen, within } from "@testing-library/react";
import { API, CLASSIFICACAO, EPL, naoEncontrado, renderizar, respostas } from "@/test/futebol";
import { server } from "@/test/server";
import { TelaLiga } from "./liga";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const CLASSIFICACAO_URL = `${API}/ligas/epl/classificacao`;

it("mostra a classificação da temporada atual e o nome na aba", async () => {
  respostas({ [`${API}/ligas/epl`]: EPL, [CLASSIFICACAO_URL]: CLASSIFICACAO });
  renderizar(<TelaLiga ligaId="epl" aba="classificacao" />);
  const tabela = await screen.findByRole("table");
  expect(within(tabela).getByText("Arsenal")).toBeInTheDocument();
  expect(within(tabela).getByText("Leeds United")).toBeInTheDocument();
  expect(screen.queryByText(/Calculada pela plataforma/)).not.toBeInTheDocument();
  expect(document.title).toBe("Premier League · Smart Soccer Hub");
});

it("avisa quando a classificação é calculada dos jogos", async () => {
  respostas({
    [`${API}/ligas/epl`]: EPL,
    [CLASSIFICACAO_URL]: { ...CLASSIFICACAO, oficial: false },
  });
  renderizar(<TelaLiga ligaId="epl" aba="classificacao" temporada={2025} />);
  expect(await screen.findByText(/Calculada pela plataforma/)).toBeInTheDocument();
});

it("diz que a liga não existe quando a API responde 404", async () => {
  server.use(naoEncontrado(`${API}/ligas/serie-z`, "liga não encontrada"));
  renderizar(<TelaLiga ligaId="serie-z" aba="classificacao" />);
  expect(await screen.findByText(/Não encontramos a liga/)).toBeInTheDocument();
});

it("mostra a liga que veio só do bucket, sem país, sem inventar um", async () => {
  const SO_DO_BUCKET = { ...EPL, pais: null, temporadas: [EPL.temporada_atual] };
  respostas({ [`${API}/ligas/epl`]: SO_DO_BUCKET, [CLASSIFICACAO_URL]: CLASSIFICACAO });
  renderizar(<TelaLiga ligaId="epl" aba="classificacao" />);
  expect(await screen.findByText("1 temporada na fonte")).toBeInTheDocument();
  expect(screen.queryByText(/null/)).not.toBeInTheDocument();
});
