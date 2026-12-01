import type { Metadata } from "next";
import { TelaPredicoes } from "@/components/telas/predicoes";

export const metadata: Metadata = { title: "Predições" };

export default async function PredicoesPage({
  searchParams,
}: {
  searchParams: Promise<{ liga?: string }>;
}) {
  const { liga } = await searchParams;
  return <TelaPredicoes liga={liga && /^[\w-]{1,60}$/.test(liga) ? liga : undefined} />;
}
