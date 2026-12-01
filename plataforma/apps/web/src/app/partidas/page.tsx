import type { Metadata } from "next";
import { TelaPartidas } from "@/components/telas/partidas";

export const metadata: Metadata = { title: "Partidas" };

export default async function PartidasPage({
  searchParams,
}: {
  searchParams: Promise<{ data?: string }>;
}) {
  const { data } = await searchParams;
  return <TelaPartidas dia={data && /^\d{4}-\d{2}-\d{2}$/.test(data) ? data : undefined} />;
}
