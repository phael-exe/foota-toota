import type { Metadata } from "next";
import { TelaMeuTime } from "@/components/telas/meu-time";

export const metadata: Metadata = { title: "Meu time" };

export default function MeuTimePage() {
  return <TelaMeuTime />;
}
