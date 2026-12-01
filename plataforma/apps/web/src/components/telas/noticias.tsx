"use client";

import { listNewsOptions } from "@soccer-hub/api-client";
import { cn, Notice, PageHeader, StatusChip } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { diaCurto, hora } from "@/lib/datas";
import { Consulta, Pagina, Secao } from "./partes";

const IDIOMAS = [
  { id: undefined, nome: "Todas" },
  { id: "pt-BR", nome: "Português" },
  { id: "en-GB", nome: "Inglês" },
  { id: "es-ES", nome: "Espanhol" },
];

/** O endereço da lista com um filtro trocado e o outro mantido. */
function hrefNoticias(idioma: string | undefined, todas: boolean): string {
  const busca = new URLSearchParams();
  if (idioma) busca.set("idioma", idioma);
  if (todas) busca.set("esporte", "todos");
  const query = busca.toString();
  return query ? `/noticias?${query}` : "/noticias";
}

const PILULA =
  "inline-flex min-h-11 items-center rounded-pill border px-4.5 text-body-sm font-semibold";
const PILULA_ATUAL = "border-accent-line bg-accent-wash text-accent-ink";
const PILULA_OUTRA = "border-line text-ink-muted hover:text-ink";

/** `todas`: também as de outros esportes; por padrão, só as de futebol. */
export function TelaNoticias({ idioma, todas = false }: { idioma?: string; todas?: boolean }) {
  const noticias = useQuery(
    listNewsOptions({ query: { idioma, limite: 50, futebol: todas ? undefined : true } }),
  );
  return (
    <Pagina>
      <PageHeader
        breadcrumb={["Smart Soccer Hub"]}
        title="Notícias"
        subtitle="O título, a fonte e o link para a matéria"
      />
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <nav aria-label="Esporte" className="flex flex-wrap gap-2">
          {[
            { nome: "Futebol", todas: false },
            { nome: "Todos os esportes", todas: true },
          ].map((e) => (
            <Link
              key={e.nome}
              href={hrefNoticias(idioma, e.todas)}
              aria-current={e.todas === todas ? "page" : undefined}
              className={cn(PILULA, e.todas === todas ? PILULA_ATUAL : PILULA_OUTRA)}
            >
              {e.nome}
            </Link>
          ))}
        </nav>
        <nav aria-label="Idioma" className="flex flex-wrap gap-2">
          {IDIOMAS.map((i) => (
            <Link
              key={i.nome}
              href={hrefNoticias(i.id, todas)}
              aria-current={i.id === idioma ? "page" : undefined}
              className={cn(PILULA, i.id === idioma ? PILULA_ATUAL : PILULA_OUTRA)}
            >
              {i.nome}
            </Link>
          ))}
        </nav>
      </div>
      <Secao id="lista" titulo={todas ? "Notícias de todos os esportes" : "Notícias de futebol"}>
        <Consulta consulta={noticias} o_que="as notícias">
          {(lista) => (
            <ul className="flex flex-col">
              {lista.map((n) => (
                <li key={n.id}>
                  <article className="grid grid-cols-1 gap-1 border-t border-line py-3.5 md:grid-cols-[calc(var(--spacing)*28)_minmax(0,1fr)_auto] md:items-center md:gap-4">
                    <span className="text-caption text-ink-faint tabular-nums">
                      {diaCurto(n.publicada_em)} · {hora(n.publicada_em)}
                    </span>
                    <a
                      href={n.url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-body text-ink hover:text-accent-ink"
                    >
                      {n.titulo}
                    </a>
                    <span className="flex items-center gap-2 text-caption text-ink-muted">
                      {n.fonte}
                      <StatusChip tone="neutral">{n.idioma}</StatusChip>
                    </span>
                  </article>
                </li>
              ))}
            </ul>
          )}
        </Consulta>
      </Secao>
      <Notice title="Só o título, a fonte e o link">
        O texto integral vem na fonte, mas o direito é de quem publicou: a plataforma mostra o
        título e manda para o site original. O texto inteiro serve ao chat, que resume e cita a
        fonte.
      </Notice>
    </Pagina>
  );
}
