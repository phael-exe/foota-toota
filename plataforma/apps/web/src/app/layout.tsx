import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import { AvisoDosDados } from "@/components/casco/aviso-dos-dados";
import { BarraDoCelular } from "@/components/casco/barra-do-celular";
import { CabecalhoDoCelular } from "@/components/casco/cabecalho-do-celular";
import { FaixaDeNoticias } from "@/components/casco/faixa-de-noticias";
import { Lateral } from "@/components/casco/lateral";
import { Providers } from "./providers";
import "./globals.css";
import localFont from "next/font/local";
import { cn } from "@soccer-hub/design-system";

// A fonte do design system, do mesmo arquivo das prévias de referência: um arquivo só, igual em
// qualquer sistema, e o build não depende de baixar do Google. O theme.css lê a variável em --font-sans.
const jakarta = localFont({
  src: "../../../../design-system/fonts/PlusJakartaSans-Variable.woff2",
  weight: "200 800",
  variable: "--font-jakarta",
});

export const metadata: Metadata = {
  title: { default: "Smart Soccer Hub", template: "%s · Smart Soccer Hub" },
  description: "Ligas, partidas, times e predições de futebol, com um chat de IA.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR" data-theme="dark" className={cn("font-sans", jakarta.variable)}>
      <body className="min-h-screen bg-canvas text-body text-ink antialiased">
        <Providers>
          <div className="flex min-h-screen">
            <Lateral />
            {/* No celular, o espaço de baixo é da barra de navegação. */}
            <div className="flex min-w-0 flex-1 flex-col pb-14 lg:pb-0">
              <CabecalhoDoCelular />
              <AvisoDosDados />
              {children}
              <footer className="mx-auto w-full max-w-7xl px-4 pt-2 pb-8 text-body-sm text-ink-muted lg:px-10">
                <Link href="/privacidade" className="hover:underline">
                  Política de Privacidade
                </Link>
              </footer>
              <FaixaDeNoticias />
            </div>
          </div>
          <BarraDoCelular />
        </Providers>
      </body>
    </html>
  );
}
