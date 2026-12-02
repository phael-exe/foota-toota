// As datas da plataforma, sempre no horário de Brasília: a API manda ISO em UTC.
const FUSO = "America/Sao_Paulo";

const semana = new Intl.DateTimeFormat("pt-BR", { timeZone: FUSO, weekday: "short" });
const diaEMes = new Intl.DateTimeFormat("pt-BR", {
  timeZone: FUSO,
  day: "2-digit",
  month: "2-digit",
});
const diaMesEAno = new Intl.DateTimeFormat("pt-BR", {
  timeZone: FUSO,
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
});
const horaEMinuto = new Intl.DateTimeFormat("pt-BR", {
  timeZone: FUSO,
  hour: "2-digit",
  minute: "2-digit",
});
// O en-CA escreve a data como AAAA-MM-DD, o formato dos endereços (/partidas?data=).
const iso = new Intl.DateTimeFormat("en-CA", {
  timeZone: FUSO,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});

/** "Dom", sem o ponto do pt-BR ("dom.") e com a inicial maiúscula. */
function diaDaSemana(d: Date): string {
  const nome = semana.format(d).replace(".", "");
  return nome.charAt(0).toUpperCase() + nome.slice(1);
}

/** "04/10/2026" */
export function data(quando: string): string {
  return diaMesEAno.format(new Date(quando));
}

/** "Dom, 04/10" */
export function dia(quando: string): string {
  const d = new Date(quando);
  return `${diaDaSemana(d)}, ${diaEMes.format(d)}`;
}

/** "Dom, 04/10/2026" */
export function diaCompleto(quando: string): string {
  const d = new Date(quando);
  return `${diaDaSemana(d)}, ${diaMesEAno.format(d)}`;
}

/** "04/10" */
export function diaCurto(quando: string): string {
  return diaEMes.format(new Date(quando));
}

/** "2026-10-04": o dia em Brasília. */
export function diaIso(quando: string): string {
  return iso.format(new Date(quando));
}

/** "11:00" */
export function hora(quando: string): string {
  return horaEMinuto.format(new Date(quando));
}

/** O meio-dia de Brasília do dia "2026-10-04" (15:00 UTC): formatado, cai no mesmo dia. */
export function meioDia(diaIso: string): string {
  return `${diaIso}T15:00:00Z`;
}

/** O dia "2026-10-04" mais `dias` (negativo volta), de novo como "AAAA-MM-DD". */
export function somarDias(diaIso: string, dias: number): string {
  const [ano, mes, d] = diaIso.split("-").map(Number);
  return new Date(Date.UTC(ano!, mes! - 1, d! + dias, 12)).toISOString().slice(0, 10);
}
