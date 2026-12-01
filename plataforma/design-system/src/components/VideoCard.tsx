"use client";

import { useState } from "react";
import { cn } from "../lib/cn";
import { Icon } from "./Icon";

export interface VideoCardProps {
  /** O id do vídeo no YouTube: 11 caracteres de letras, números, "-" e "_". */
  videoId: string;
  titulo: string;
  canal: string;
  className?: string;
}

// O padrão dos ids do YouTube. Um id fora dele nunca vira endereço de iframe nem de imagem.
const ID_DO_VIDEO = /^[A-Za-z0-9_-]{11}$/;

/**
 * O vídeo que o assistente traz para a conversa. Começa na miniatura e só carrega o player do
 * YouTube (no domínio sem cookies) quando a pessoa toca: a conversa fica leve e o Google não grava
 * nada antes do toque. Título e canal entram como texto.
 */
export function VideoCard({ videoId, titulo, canal, className }: VideoCardProps) {
  const [tocando, setTocando] = useState(false);
  if (!ID_DO_VIDEO.test(videoId)) return null;
  return (
    <figure
      className={cn(
        "m-0 flex w-full max-w-lg flex-col overflow-hidden rounded-lg bg-surface inset-ring inset-ring-line",
        className,
      )}
    >
      <div className="relative aspect-video w-full bg-surface-sunken">
        {tocando ? (
          <iframe
            src={`https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&rel=0`}
            title={titulo}
            allow="autoplay; encrypted-media; picture-in-picture"
            allowFullScreen
            referrerPolicy="strict-origin-when-cross-origin"
            className="absolute inset-0 size-full border-0"
          />
        ) : (
          <button
            type="button"
            onClick={() => setTocando(true)}
            aria-label={`Tocar: ${titulo}`}
            className="group absolute inset-0 cursor-pointer focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-focus-ring"
          >
            {/* Só a miniatura do YouTube, sem enviar de onde veio. */}
            <img
              src={`https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`}
              alt=""
              referrerPolicy="no-referrer"
              loading="lazy"
              className="size-full object-cover"
            />
            <span className="absolute inset-0 flex items-center justify-center bg-canvas/40 transition-colors group-hover:bg-canvas/20">
              <span className="flex size-14 items-center justify-center rounded-pill bg-accent text-on-accent inset-ring inset-ring-accent-edge">
                {/* O triângulo é do cartão: a vitrine confere a família de ícones com a referência. */}
                <svg
                  viewBox="0 0 24 24"
                  width={24}
                  height={24}
                  aria-hidden="true"
                  className="translate-x-px fill-current"
                >
                  <path d="M8.5 5.5v13l10-6.5Z" />
                </svg>
              </span>
            </span>
          </button>
        )}
      </div>
      <figcaption className="flex flex-col gap-1 px-4 py-3">
        <span className="text-body font-medium text-ink">{titulo}</span>
        <span className="text-caption text-ink-muted">{canal}</span>
        <a
          href={`https://www.youtube.com/watch?v=${videoId}`}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-1 inline-flex items-center gap-1.5 self-start text-body-sm text-accent-ink underline underline-offset-2"
        >
          <Icon name="link" size={14} />
          Abrir no YouTube
        </a>
      </figcaption>
    </figure>
  );
}
