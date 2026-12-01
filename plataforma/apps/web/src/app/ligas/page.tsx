import type { Metadata } from "next";
import { TelaLigas } from "@/components/telas/ligas";

export const metadata: Metadata = { title: "Ligas" };

export default function LigasPage() {
  return <TelaLigas />;
}
