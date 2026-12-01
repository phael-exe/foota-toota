import { notFound } from "next/navigation";
import { TelaJogo } from "@/components/telas/jogo";

export default async function JogoPage({
  params,
}: {
  params: Promise<{ liga: string; data: string; confronto: string }>;
}) {
  const { liga, data, confronto } = await params;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(data)) notFound();
  return <TelaJogo ligaId={liga} dia={data} confronto={confronto} />;
}
