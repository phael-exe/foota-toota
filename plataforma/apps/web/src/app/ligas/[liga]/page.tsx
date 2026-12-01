import { type AbaDaLiga, TelaLiga } from "@/components/telas/liga";

const ABAS: AbaDaLiga[] = ["classificacao", "jogos", "predicoes"];

export default async function LigaPage({
  params,
  searchParams,
}: {
  params: Promise<{ liga: string }>;
  searchParams: Promise<{ aba?: string; temporada?: string }>;
}) {
  const { liga } = await params;
  const { aba, temporada } = await searchParams;
  const atual = ABAS.find((a) => a === aba) ?? "classificacao";
  const ano = temporada && /^\d{4}$/.test(temporada) ? Number(temporada) : undefined;
  return <TelaLiga ligaId={liga} aba={atual} temporada={ano} />;
}
