import { render, screen, within } from "@testing-library/react";
import { FormGuide } from "./FormGuide";
import { MatchCard } from "./MatchCard";
import { PredictionBar } from "./PredictionBar";
import { StandingsTable, type StandingsRow } from "./StandingsTable";

it("a forma diz cada resultado por extenso e a derrota é o contorno vermelho", () => {
  render(<FormGuide results={["V", "E", "D"]} label="Últimos jogos do Arsenal" />);
  const form = screen.getByRole("img", {
    name: "Últimos jogos do Arsenal: vitória, empate, derrota",
  });
  const [v, e, d] = Array.from(form.children);
  expect(v).toHaveTextContent("V");
  expect(e).toHaveTextContent("E");
  expect(d).toHaveClass("text-danger-ink", "inset-ring-danger-ink", "bg-transparent");
});

it("a predição mostra sempre mandante, empate e visitante, nessa ordem", () => {
  render(
    <PredictionBar home={0.476} draw={0.27} away={0.254} homeLabel="Arsenal" awayLabel="Chelsea" />,
  );
  const rows = screen.getByRole("figure").lastElementChild!.children;
  expect(Array.from(rows).map((r) => r.textContent)).toEqual([
    "Arsenal48%",
    "Empate27%",
    "Chelsea25%",
  ]);
});

it("título vazio não desenha a régua do título", () => {
  render(<PredictionBar title="" home={0.5} draw={0.24} away={0.26} />);
  expect(screen.getByRole("figure").querySelector("figcaption")).toBeNull();
});

it("a predição compacta tem um nome acessível com as três chances", () => {
  render(<PredictionBar variant="compact" home={0.5} draw={0.24} away={0.26} />);
  expect(
    screen.getByRole("img", { name: "Mandante 50%, Empate 24%, Visitante 26%" }),
  ).toBeInTheDocument();
});

const arsenal = { name: "Arsenal", code: "ARS", form: ["V", "V", "E"] as const };
const chelsea = { name: "Chelsea", code: "CHE" };

it("a partida agendada mostra o horário e o chip de agendada", () => {
  render(
    <MatchCard
      home={arsenal}
      away={chelsea}
      time="16:00"
      date="19/10"
      round="Rodada 8"
      competition="Premier League"
    />,
  );
  expect(screen.getByText("16:00")).toBeInTheDocument();
  expect(screen.getByText("Agendado")).toBeInTheDocument();
  expect(screen.getByText("Premier League · Rodada 8")).toBeInTheDocument();
});

it("a partida adiada não mostra horário", () => {
  render(<MatchCard status="postponed" home={arsenal} away={chelsea} date="19/10" />);
  expect(screen.getByText("Adiado")).toBeInTheDocument();
  expect(screen.getByText("19/10")).toBeInTheDocument();
  expect(screen.queryByText(/\d{2}:\d{2}/)).not.toBeInTheDocument();
});

it("a partida ao vivo mostra o placar com meia-risca e o minuto", () => {
  render(
    <MatchCard
      status="live"
      home={{ ...arsenal, score: 2 }}
      away={{ ...chelsea, score: 1 }}
      minute={67}
      prediction={{ home: 0.48, draw: 0.27, away: 0.25 }}
    />,
  );
  expect(screen.getByText("2 – 1")).toHaveClass("text-accent-ink");
  expect(screen.getByText("67'")).toHaveAttribute("aria-label", "67 minutos");
  expect(screen.getByText("Ao vivo")).toBeInTheDocument();
  expect(
    screen.getByRole("img", { name: "Arsenal 48%, Empate 27%, Chelsea 25%" }),
  ).toBeInTheDocument();
});

it("a partida encerrada usa o chip neutro", () => {
  render(
    <MatchCard status="finished" home={{ ...arsenal, score: 0 }} away={{ ...chelsea, score: 0 }} />,
  );
  expect(screen.getByText("Encerrado")).toHaveClass("bg-surface-raised");
  expect(screen.getByText("0 – 0")).not.toHaveClass("text-accent-ink");
});

const row = (r: Partial<StandingsRow>): StandingsRow => ({
  pos: 1,
  team: "Arsenal",
  code: "ARS",
  played: 8,
  won: 6,
  drawn: 1,
  lost: 1,
  goalDiff: 12,
  points: 19,
  form: ["V", "V", "E", "V", "D"],
  ...r,
});

it("a classificação tem as colunas da tabela, o saldo com sinal e a zona em selo", () => {
  render(
    <StandingsTable
      rows={[
        row({ zone: true }),
        row({ pos: 18, team: "Burnley", code: "BUR", goalDiff: -7, points: 5 }),
      ]}
    />,
  );
  expect(screen.getByRole("region", { name: "Classificação" })).toHaveAttribute("tabindex", "0");
  const table = screen.getByRole("table", { name: "Classificação" });
  expect(within(table).getByTitle("Saldo de gols")).toHaveTextContent("SG");
  const headers = within(table)
    .getAllByRole("columnheader")
    .map((h) => h.textContent);
  expect(headers).toEqual(["#", "Clube", "J", "V", "E", "D", "SG", "Pts", "Forma"]);
  const [, primeira, segunda] = within(table).getAllByRole("row");
  expect(primeira).toHaveTextContent("+12");
  expect(segunda).toHaveTextContent("-7");
  const posicao = (linha: HTMLElement) => within(linha).getAllByRole("cell")[0]!.firstElementChild;
  expect(posicao(primeira!)).toHaveClass("bg-accent-wash");
  expect(posicao(segunda!)).not.toHaveClass("bg-accent-wash");
});

it("o nome do time vira link para a página dele, no card e na tabela", () => {
  render(
    <>
      <MatchCard home={{ ...arsenal, href: "/times/arsenal" }} away={chelsea} time="16:00" />
      <StandingsTable
        rows={[
          {
            pos: 1,
            team: "Liverpool",
            code: "LIV",
            played: 1,
            won: 1,
            drawn: 0,
            lost: 0,
            goalDiff: 2,
            points: 3,
            href: "/times/liverpool",
          },
        ]}
      />
    </>,
  );
  expect(screen.getByRole("link", { name: "Arsenal" })).toHaveAttribute("href", "/times/arsenal");
  expect(screen.queryByRole("link", { name: "Chelsea" })).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: /Liverpool/ })).toHaveAttribute(
    "href",
    "/times/liverpool",
  );
});
