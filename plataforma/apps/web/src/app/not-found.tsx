import type { Metadata } from "next";
import { NaoEncontrado, Pagina } from "@/components/telas/partes";

export const metadata: Metadata = { title: "Página não encontrada" };

export default function PaginaNaoEncontrada() {
  return (
    <Pagina>
      <NaoEncontrado o_que="esta página" />
    </Pagina>
  );
}
