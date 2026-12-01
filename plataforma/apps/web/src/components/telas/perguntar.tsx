"use client";

import { Alert, Button, cn, ConversationList, IconButton, Notice } from "@soccer-hub/design-system";
import { useState } from "react";
import { ChatRuntimeProvider } from "@/components/chat/chat-runtime-provider";
import { Conversa, SUBTITULO_DO_CHAT, TITULO_DO_CHAT } from "@/components/chat/conversa";
import {
  abrirConversa,
  type Conversa as ConversaDaAba,
  conversaDaAba,
  esquecerConversa,
} from "@/components/chat/historico";
import { legenda, useConversas, useGerenciarConversas } from "@/lib/conversas";
import { LOGIN_URL, useConta } from "@/lib/meu-time";
import { usePainelDeConversas } from "@/lib/painel-de-conversas";
import { Carregando, Pagina } from "./partes";

const SUGESTOES = [
  "Como está a tabela do Brasileirão?",
  "Quem está na zona de rebaixamento?",
  "Como o Flamengo foi nos últimos 5 jogos?",
  "Qual o histórico de Celtic x Rangers?",
];

/** O chat: para quem está logado e tem o e-mail liberado (o /me diz em `chat_liberado`). */
export function TelaPerguntar({ pergunta }: { pergunta?: string }) {
  const { carregando, usuario } = useConta();
  const liberado = Boolean(usuario?.chat_liberado);
  return (
    <Pagina className={liberado ? "max-w-none py-4 lg:px-4 lg:py-6" : "max-w-3xl"}>
      {liberado ? null : (
        <div className="flex flex-col gap-2">
          <span className="text-kicker text-accent-ink uppercase">Assistente</span>
          <h1 className="text-title-lg">{TITULO_DO_CHAT}</h1>
          <p className="text-body text-ink-soft">{SUBTITULO_DO_CHAT}</p>
        </div>
      )}
      {carregando ? (
        <Carregando o_que="a sua conta" />
      ) : !usuario ? (
        <div className="flex flex-col items-start gap-4">
          <Notice title="Entre para perguntar">
            O assistente é só para quem tem conta. Entre com o Google e você volta para cá.
          </Notice>
          <Button href={`${LOGIN_URL}?voltar=/perguntar`}>Entrar com Google</Button>
        </div>
      ) : !usuario.chat_liberado ? (
        <Notice title="Seu acesso ao chat ainda não foi liberado">
          O assistente está em teste com um grupo pequeno. Enquanto isso, as ligas, os jogos e as
          predições estão todos abertos.
        </Notice>
      ) : (
        <AreaDoChat pergunta={pergunta} />
      )}
    </Pagina>
  );
}

/**
 * A conversa e, ao lado, as conversas antigas da conta (ADR 0015). A lateral abre com o botão de
 * recolher, o "Nova conversa" e a lista, ou recolhe numa faixa só com os ícones de abrir e de nova
 * conversa (no celular, a lista abre acima do chat). A escolha fica no navegador; recolhida, a
 * conversa fica centralizada na página.
 */
function AreaDoChat({ pergunta }: { pergunta?: string }) {
  const lista = useConversas();
  const { abrir, apagar, apagarTodas } = useGerenciarConversas();
  // Uma conversa nova é um provedor novo: a key o remonta, lendo a conversa que está na aba.
  const [conversa, setConversa] = useState(0);
  // A conversa do chat vem daqui, e não do sessionStorage: abrir uma conversa e o chat mostrar
  // outra (a gravação na aba falhou) gravaria as perguntas na conversa errada.
  const [aberta, setAberta] = useState<ConversaDaAba>(conversaDaAba);
  const ativa = aberta.threadId;
  const [abertas, alternar] = usePainelDeConversas();
  const [falhou, setFalhou] = useState(false);

  const recomecar = () => {
    esquecerConversa();
    setAberta(conversaDaAba());
    setConversa((n) => n + 1);
  };
  const abrirUma = async (id: string) => {
    if (id === ativa) return;
    try {
      const detalhe = await abrir(id);
      setAberta(abrirConversa(detalhe));
      setConversa((n) => n + 1);
      setFalhou(false);
    } catch {
      setFalhou(true);
    }
  };
  const apagarUma = async (id: string) => {
    try {
      await apagar(id);
      if (id === ativa) recomecar();
      setFalhou(false);
    } catch {
      setFalhou(true);
    }
  };
  const apagarTudo = async () => {
    try {
      await apagarTodas();
      recomecar();
      setFalhou(false);
    } catch {
      setFalhou(true);
    }
  };

  const itens = (lista.data ?? []).map((c) => ({
    id: c.thread_id,
    title: c.titulo,
    subtitle: legenda(c),
  }));
  return (
    <div
      className={cn(
        "grid gap-4 lg:gap-6",
        abertas
          ? "lg:grid-cols-[17rem_minmax(0,1fr)]"
          : "lg:grid-cols-[calc(var(--spacing)*9)_minmax(0,1fr)_calc(var(--spacing)*9)]",
      )}
    >
      <aside
        id="conversas-antigas"
        className={cn(
          "flex self-start",
          abertas ? "flex-col gap-3" : "items-center gap-1 lg:flex-col",
        )}
      >
        <IconButton
          icon="panel"
          label={abertas ? "Ocultar as conversas" : "Mostrar as conversas"}
          aria-expanded={abertas}
          aria-controls="conversas-antigas"
          onClick={alternar}
        />
        {abertas ? (
          <>
            <Button
              size="sm"
              variant="secondary"
              icon="plus"
              className="self-start"
              onClick={recomecar}
            >
              Nova conversa
            </Button>
            {lista.isPending ? (
              <p className="px-1 text-body-sm text-ink-muted">Carregando as conversas…</p>
            ) : lista.isError ? (
              <p className="px-1 text-body-sm text-ink-muted">
                Não deu para carregar as conversas.
              </p>
            ) : (
              <ConversationList
                items={itens}
                activeId={ativa}
                onSelect={abrirUma}
                onDelete={apagarUma}
                onDeleteAll={apagarTudo}
              />
            )}
            {falhou ? (
              <Alert title="Não deu para concluir">Tente de novo em instantes.</Alert>
            ) : null}
          </>
        ) : (
          <IconButton icon="edit" label="Nova conversa" onClick={recomecar} />
        )}
      </aside>
      <div className={cn("min-w-0", !abertas && "lg:col-start-2")}>
        <ChatRuntimeProvider key={conversa} conversa={aberta}>
          <Conversa sugestoes={SUGESTOES} pergunta={pergunta} />
        </ChatRuntimeProvider>
      </div>
    </div>
  );
}
