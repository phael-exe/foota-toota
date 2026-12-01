import type { IconName } from "@soccer-hub/design-system";

export interface ItemDeNavegacao {
  href: string;
  label: string;
  icon: IconName;
}

export const GRUPOS: { label?: string; items: ItemDeNavegacao[] }[] = [
  { items: [{ href: "/", label: "Início", icon: "grid" }] },
  {
    label: "Futebol",
    items: [
      { href: "/ligas", label: "Ligas", icon: "table" },
      { href: "/partidas", label: "Partidas", icon: "ball" },
      { href: "/predicoes", label: "Predições", icon: "trend" },
      { href: "/times", label: "Times", icon: "shirt" },
      { href: "/noticias", label: "Notícias", icon: "notes" },
    ],
  },
  {
    label: "Assistente",
    items: [
      { href: "/perguntar", label: "Perguntar", icon: "chat" },
      { href: "/sobre-o-modelo", label: "Sobre o modelo", icon: "settings" },
    ],
  },
];

// Só para quem tem conta: a página do time do coração.
export const MEU_TIME: ItemDeNavegacao = { href: "/meu-time", label: "Meu time", icon: "heart" };

// A barra do celular: as quatro do protótipo, mais as predições.
export const BARRA_DO_CELULAR: ItemDeNavegacao[] = [
  { href: "/", label: "Início", icon: "grid" },
  { href: "/ligas", label: "Ligas", icon: "table" },
  { href: "/partidas", label: "Partidas", icon: "ball" },
  { href: "/predicoes", label: "Predições", icon: "trend" },
  { href: "/perguntar", label: "Perguntar", icon: "chat" },
];

/** O item ativo é o da seção da página: a partida conta como "Partidas", o time como "Times". */
export function ativo(href: string, caminho: string): boolean {
  if (href === "/") return caminho === "/";
  if (href === "/partidas") return caminho.startsWith("/partidas") || caminho.startsWith("/jogos");
  return caminho === href || caminho.startsWith(`${href}/`);
}
