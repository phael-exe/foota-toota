"use client";

import { ConversationList } from "@soccer-hub/design-system";
import { useState } from "react";

const ITENS = [
  { id: "c1", title: "Quem lidera o Brasileirão?", subtitle: "hoje, 14:32 · 6 mensagens" },
  {
    id: "c2",
    title: "Me mostra um vídeo com notícias do Flamengo",
    subtitle: "ontem · 4 mensagens",
  },
  { id: "c3", title: "Qual o histórico de Celtic x Rangers?", subtitle: "12/11 · 2 mensagens" },
];

/** A lista de conversas da vitrine, com estado de verdade: abrir, apagar e apagar todas. */
export function AmostraDeConversas() {
  const [itens, setItens] = useState(ITENS);
  const [aberta, setAberta] = useState<string | null>("c1");
  return (
    <div className="w-full max-w-72">
      <ConversationList
        items={itens}
        activeId={aberta}
        onSelect={setAberta}
        onDelete={(id) => setItens((l) => l.filter((i) => i.id !== id))}
        onDeleteAll={() => setItens([])}
      />
    </div>
  );
}
