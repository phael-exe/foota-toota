import type { MatchTeam, StandingsRow } from "@soccer-hub/design-system";
// A cor de cada clube é dado do time, não token visual: fica no JSON, fora das regras de aderência.
import clubes from "./clubes.json";

// Os mesmos dados das prévias de referência (design-system/reference/previas): o E2E compara as duas.
export const { ARS, CHE, LIV, MCI, NEW, AVL } = clubes;
export const CLUBES = [ARS, CHE, LIV, MCI, NEW, AVL];

type ComPlacar = MatchTeam & { score: number };

export const PARTIDAS: {
  agendada: { home: MatchTeam; away: MatchTeam };
  aoVivo: { home: ComPlacar; away: ComPlacar };
  encerrada: { home: ComPlacar; away: ComPlacar };
} = {
  agendada: {
    home: { ...ARS, form: ["V", "V", "E", "D", "V"] },
    away: { ...CHE, form: ["E", "V", "E", "V", "V"] },
  },
  aoVivo: { home: { ...LIV, score: 2 }, away: { ...MCI, score: 1 } },
  encerrada: { home: { ...NEW, score: 0 }, away: { ...AVL, score: 0 } },
};

const linha = (
  pos: number,
  clube: { name: string; code: string; color: string },
  [played, won, drawn, lost, goalDiff, points]: number[],
  form: StandingsRow["form"],
  extra: Partial<StandingsRow> = {},
): StandingsRow => ({
  pos,
  team: clube.name,
  code: clube.code,
  color: clube.color,
  played: played!,
  won: won!,
  drawn: drawn!,
  lost: lost!,
  goalDiff: goalDiff!,
  points: points!,
  form,
  ...extra,
});

export const CLASSIFICACAO: StandingsRow[] = [
  linha(1, LIV, [8, 6, 1, 1, 11, 19], ["V", "V", "E", "V", "V"], { zone: true }),
  linha(2, ARS, [8, 5, 2, 1, 9, 17], ["V", "E", "V", "V", "D"], { zone: true, highlight: true }),
  linha(3, MCI, [8, 5, 1, 2, 8, 16], ["D", "V", "V", "E", "V"], { zone: true }),
  linha(4, CHE, [8, 4, 3, 1, 5, 15], ["E", "V", "E", "V", "V"], { zone: true }),
  linha(5, AVL, [8, 4, 2, 2, 2, 14], ["V", "D", "V", "E", "V"]),
  linha(6, NEW, [8, 3, 4, 1, 3, 13], ["E", "E", "V", "E", "D"]),
];
