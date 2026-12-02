// A sigla do clube vai em branco (on-team) sobre a cor dele, ou em preto (on-team-dark) quando a cor
// é clara demais para o branco passar de 4,5:1 (DESIGN.md). A cor é dado do time, não token.
const MINIMO = 4.5;

/** Os canais 0–255 de "#rgb", "#rrggbb" ou "rgb(r, g, b)"; `null` para outro formato. */
function canais(cor: string): [number, number, number] | null {
  const c = cor.trim().toLowerCase();
  const hex = /^#([0-9a-f]{3}|[0-9a-f]{6})$/.exec(c)?.[1];
  if (hex) {
    const cheio = hex.length === 3 ? [...hex].map((h) => h + h).join("") : hex;
    return [0, 2, 4].map((i) => parseInt(cheio.slice(i, i + 2), 16)) as [number, number, number];
  }
  const rgb = /^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/.exec(c);
  return rgb ? [Number(rgb[1]), Number(rgb[2]), Number(rgb[3])] : null;
}

/** A luminância relativa da WCAG 2. */
function luminancia([r, g, b]: [number, number, number]): number {
  const linear = (v: number) => {
    const s = v / 255;
    return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b);
}

/** Se o branco é legível (4,5:1) sobre a cor. Cor em formato desconhecido fica com o branco. */
export function brancoLegivel(cor: string): boolean {
  const rgb = canais(cor);
  if (!rgb) return true;
  return 1.05 / (luminancia(rgb) + 0.05) >= MINIMO;
}
