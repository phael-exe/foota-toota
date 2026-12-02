"use client";

import { listTickerNewsOptions, type Noticia } from "@soccer-hub/api-client";
import { cn } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import { useId } from "react";
import { useConta } from "@/lib/meu-time";

const LIMITE = 10;
// O tempo de uma volta por notícia: devagar o bastante para ler a frase inteira.
const SEGUNDOS_POR_NOTICIA = 8;

/**
 * A faixa no pé de toda página com as últimas notícias de futebol, numa linha cada. Quem tem time
 * do coração vê as do time primeiro. Rola sozinha e para com o mouse ou o foco; com movimento
 * reduzido, vira uma lista parada que rola de lado. Sem notícias (carregando, falha ou lista
 * vazia), não aparece.
 */
export function FaixaDeNoticias() {
  const titulo = useId();
  const { carregando, meuTime } = useConta();
  // Espera a conta: sem isso, o visitante e o torcedor pediriam duas vezes.
  const { data: noticias } = useQuery({
    ...listTickerNewsOptions({ query: { limite: LIMITE, time_id: meuTime?.id } }),
    enabled: !carregando,
  });
  if (!noticias?.length) return null;
  const duracao = { animationDuration: `${noticias.length * SEGUNDOS_POR_NOTICIA}s` };
  return (
    <section
      aria-labelledby={titulo}
      data-faixa-de-noticias
      // Presa ao pé da tela (no celular, acima da barra de navegação), mas no fluxo da página: o
      // fim do conteúdo nunca fica embaixo dela.
      className="sticky bottom-14 z-10 mt-auto flex h-10 items-center border-t border-line bg-surface-sunken lg:bottom-0"
    >
      <h2
        id={titulo}
        className="flex h-full flex-none items-center border-r border-line px-4 text-label text-accent-ink uppercase lg:px-6"
      >
        Notícias
      </h2>
      <div className="group min-w-0 flex-1 overflow-hidden motion-reduce:overflow-x-auto">
        <div
          style={duracao}
          className="flex w-max animate-faixa group-focus-within:[animation-play-state:paused] group-hover:[animation-play-state:paused] motion-reduce:animate-none"
        >
          <Itens noticias={noticias} />
          {/* A cópia que fecha a volta: só para o olho, fora do leitor de tela e do Tab. */}
          <Itens noticias={noticias} copia />
        </div>
      </div>
    </section>
  );
}

function Itens({ noticias, copia = false }: { noticias: Noticia[]; copia?: boolean }) {
  return (
    <ul aria-hidden={copia || undefined} className={cn("flex", copia && "motion-reduce:hidden")}>
      {noticias.map((n) => (
        <li key={n.id} className="flex items-center gap-2 pr-8 text-body-sm whitespace-nowrap">
          <span aria-hidden className="size-1.5 flex-none rounded-pill bg-accent" />
          <a
            href={n.url}
            target="_blank"
            rel="noreferrer"
            tabIndex={copia ? -1 : undefined}
            className="rounded-xs text-ink hover:text-accent-ink focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-focus-ring"
          >
            {n.resumo_ticker ?? n.titulo} <span className="sr-only">(abre em outra aba)</span>
          </a>
          <span className="text-caption text-ink-muted">{n.fonte}</span>
        </li>
      ))}
    </ul>
  );
}
