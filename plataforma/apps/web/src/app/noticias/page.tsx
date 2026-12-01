import type { Metadata } from "next";
import { TelaNoticias } from "@/components/telas/noticias";

export const metadata: Metadata = { title: "Notícias" };

const IDIOMAS = ["pt-BR", "en-GB", "es-ES"];

export default async function NoticiasPage({
  searchParams,
}: {
  searchParams: Promise<{ idioma?: string; esporte?: string }>;
}) {
  const { idioma, esporte } = await searchParams;
  return <TelaNoticias idioma={IDIOMAS.find((i) => i === idioma)} todas={esporte === "todos"} />;
}
