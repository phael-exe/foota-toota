import { PARTIDA } from "@/test/futebol";
import { cardDaPartida, rotuloStatus } from "./futebol";

it("o card do jogo ao vivo mostra o placar parcial", () => {
  const aoVivo = { ...PARTIDA, status: "ao_vivo" as const, placar: { mandante: 1, visitante: 0 } };
  const card = cardDaPartida(aoVivo, "Premier League");
  expect(card.status).toBe("live");
  expect([card.home, card.away].map((t) => ("score" in t ? t.score : null))).toEqual([1, 0]);
  expect(rotuloStatus(aoVivo)).toBe("Ao vivo");
});

it("o jogo ao vivo ainda sem placar mostra o horário", () => {
  const card = cardDaPartida({ ...PARTIDA, status: "ao_vivo", placar: null }, "Premier League");
  expect(card.status).toBe("scheduled");
});
