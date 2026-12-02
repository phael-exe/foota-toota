/** A probabilidade como porcentagem inteira: 0,553 é "55%". */
export function pct(n: number): string {
  return `${Math.round(n * 100)}%`;
}

/** As iniciais das duas primeiras palavras do nome ("Aston Villa" é "AV"; hífen separa palavra). */
export function iniciais(nome: string): string {
  return nome
    .split(/[\s-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((palavra) => palavra[0])
    .join("")
    .toUpperCase();
}
