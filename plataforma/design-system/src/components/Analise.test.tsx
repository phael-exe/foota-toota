import { render, screen } from "@testing-library/react";
import { FactorList } from "./FactorList";
import { GoalTimeline } from "./GoalTimeline";
import { HeadToHead } from "./HeadToHead";
import { KpiCard } from "./KpiCard";
import { StatBand } from "./StatBand";

it("o fator destaca o lado melhor, e o menor vence quando menor é melhor", () => {
  render(
    <FactorList
      homeLabel="Arsenal"
      awayLabel="Chelsea"
      factors={[
        { label: "Pontos nos últimos 5", home: 10, away: 11 },
        {
          label: "Gols sofridos por jogo",
          home: 0.8,
          away: 1.1,
          homeText: "0,8",
          awayText: "1,1",
          lowerIsBetter: true,
        },
      ]}
    />,
  );
  expect(screen.getByText("11")).toHaveClass("text-accent-ink");
  expect(screen.getByText("10")).not.toHaveClass("text-accent-ink");
  expect(screen.getByText("0,8")).toHaveClass("text-accent-ink");
  expect(screen.getByText("1,1")).not.toHaveClass("text-accent-ink");
});

it("a linha do tempo de gols diz cada gol por extenso", () => {
  render(
    <GoalTimeline
      homeLabel="ARS"
      awayLabel="CHE"
      goals={[
        { minute: 12, side: "home", player: "Saka" },
        { minute: 38, side: "away", player: "Palmer" },
      ]}
    />,
  );
  expect(screen.getByRole("img", { name: "Gols da partida: 12' Saka, 38' Palmer" })).toBeVisible();
});

it("o confronto direto soma as vitórias e os empates e lista os últimos jogos", () => {
  render(
    <HeadToHead
      homeLabel="Arsenal"
      awayLabel="Chelsea"
      homeWins={9}
      draws={6}
      awayWins={7}
      last={[{ date: "04/05/2026", score: "Arsenal 1 – 1 Chelsea", competition: "Premier League" }]}
    />,
  );
  expect(screen.getByText("Vitórias Arsenal")).toBeInTheDocument();
  expect(screen.getByText("6")).not.toHaveClass("text-accent-ink"); // os empates sem o limão
  expect(screen.getByText("9")).toHaveClass("text-accent-ink");
  expect(screen.getAllByRole("listitem")).toHaveLength(1);
});

it("a faixa de números e o KPI mostram o valor e o título", () => {
  render(
    <>
      <StatBand items={[{ value: "380", title: "Partidas por temporada" }]} />
      <KpiCard label="Posição" value="1º" sub="3 pontos à frente" icon="table" />
    </>,
  );
  expect(screen.getByText("380")).toHaveClass("text-number-lg");
  expect(screen.getByText("1º")).toHaveClass("text-number");
});

it("o confronto direto leva a cada jogo quando ele tem endereço", () => {
  render(
    <HeadToHead
      homeWins={1}
      draws={0}
      awayWins={0}
      last={[
        {
          date: "01/09",
          score: "Arsenal 2 – 1 Chelsea",
          href: "/jogos/epl/2026-09-01/arsenal-x-chelsea",
        },
        { date: "01/03", score: "Chelsea 0 – 0 Arsenal" },
      ]}
    />,
  );
  expect(screen.getByRole("link", { name: "Arsenal 2 – 1 Chelsea" })).toHaveAttribute(
    "href",
    "/jogos/epl/2026-09-01/arsenal-x-chelsea",
  );
  expect(screen.queryByRole("link", { name: "Chelsea 0 – 0 Arsenal" })).not.toBeInTheDocument();
});
