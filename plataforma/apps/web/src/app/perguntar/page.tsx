import type { Metadata } from "next";
import { TelaPerguntar } from "@/components/telas/perguntar";

export const metadata: Metadata = { title: "Perguntar" };

export default async function PerguntarPage({
  searchParams,
}: {
  searchParams: Promise<{ pergunta?: string }>;
}) {
  const { pergunta } = await searchParams;
  return <TelaPerguntar pergunta={pergunta?.slice(0, 300)} />;
}
