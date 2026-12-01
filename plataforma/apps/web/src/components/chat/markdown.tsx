"use client";

import { MarkdownTextPrimitive } from "@assistant-ui/react-markdown";
import type { ComponentProps } from "react";
import remarkGfm from "remark-gfm";

const COMPONENTES = {
  // Os links da resposta (as notícias) levam para fora: abrem em outra aba, sem levar a sessão.
  a: (props: ComponentProps<"a">) => <a {...props} target="_blank" rel="noopener noreferrer" />,
  // A tabela larga rola sozinha, no celular, em vez de empurrar a conversa para o lado.
  table: (props: ComponentProps<"table">) => (
    <div className="max-w-full overflow-x-auto">
      <table {...props} />
    </div>
  ),
};

/** O texto da resposta em markdown, com tabela (GFM); o estilo vem do `ChatMessage`. */
export function TextoEmMarkdown() {
  return (
    <MarkdownTextPrimitive
      remarkPlugins={[remarkGfm]}
      components={COMPONENTES}
      className="contents"
    />
  );
}
