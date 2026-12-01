import type { ReactNode } from "react";
import { cn } from "../lib/cn";

export interface ChatMessageProps {
  role: "user" | "assistant";
  children: ReactNode;
  className?: string;
}

// A resposta chega em markdown: os elementos dela seguem o tipo e as cores do sistema.
const MARKDOWN = cn(
  "[&_strong]:font-semibold [&_strong]:text-ink",
  "[&_a]:text-accent-ink [&_a]:underline [&_a]:underline-offset-2",
  "[&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5 [&_li]:mt-1",
  "[&_h1]:text-title [&_h2]:text-title [&_h3]:font-semibold [&_h3]:text-ink",
  "[&_table]:w-full [&_table]:text-body-sm [&_th]:pb-2 [&_th]:text-left [&_th]:text-label",
  "[&_th]:text-ink-faint [&_th]:uppercase [&_td]:border-t [&_td]:border-line [&_td]:py-1.5",
  // Espaço entre as colunas: sem ele, a tabela estreita cola os cabeçalhos no celular.
  "[&_th]:pr-4 [&_th]:whitespace-nowrap [&_td]:pr-4 [&_th:last-child]:pr-0 [&_td:last-child]:pr-0",
);

/**
 * Uma mensagem do chat: a pergunta à direita, numa bolha elevada; a resposta solta na página, sem
 * bolha nem selo, com o markdown no tipo do sistema.
 */
export function ChatMessage({ role, children, className }: ChatMessageProps) {
  if (role === "user") {
    return (
      <div className={cn("flex justify-end", className)}>
        <div className="max-w-4/5 rounded-2xl bg-surface-raised px-5 py-2.5 text-body whitespace-pre-wrap text-ink inset-ring inset-ring-line">
          {children}
        </div>
      </div>
    );
  }
  return (
    <div className={cn("flex min-w-0 flex-col gap-3 text-body text-ink-soft", MARKDOWN, className)}>
      {children}
    </div>
  );
}
