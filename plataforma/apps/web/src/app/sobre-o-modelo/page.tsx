import type { Metadata } from "next";
import { TelaSobreOModelo } from "@/components/telas/sobre-o-modelo";

export const metadata: Metadata = { title: "Sobre o modelo" };

export default function SobreOModeloPage() {
  return <TelaSobreOModelo />;
}
