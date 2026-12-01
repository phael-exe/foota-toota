"use client";

import { useState } from "react";
import { cn } from "../lib/cn";
import { Button } from "./Button";
import { IconButton } from "./IconButton";

export interface ConversationItem {
  id: string;
  /** A primeira pergunta da conversa. */
  title: string;
  /** A data e o tamanho, já formatados ("hoje, 14:32 · 6 mensagens"). */
  subtitle: string;
}

export interface ConversationListProps {
  items: ConversationItem[];
  /** A conversa que está aberta no chat. */
  activeId?: string | null;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  /** Sem ele, o "Apagar todas" não aparece. */
  onDeleteAll?: () => void;
  /** O nome da lista para o leitor de tela. */
  label?: string;
  emptyText?: string;
  className?: string;
}

/**
 * As conversas antigas do chat: uma lista com o título, a data e o apagar de cada uma. A aberta fica
 * em oliva com o fio limão, como o item ativo da Sidebar. Apagar uma é direto; apagar todas pede uma
 * confirmação na própria lista.
 */
export function ConversationList({
  items,
  activeId = null,
  onSelect,
  onDelete,
  onDeleteAll,
  label = "Conversas",
  emptyText = "Nenhuma conversa ainda.",
  className,
}: ConversationListProps) {
  const [confirmando, setConfirmando] = useState(false);
  // A lista esvaziou (uma a uma) com a confirmação aberta: ela não pode voltar aberta quando a
  // próxima conversa chegar.
  if (confirmando && items.length === 0) setConfirmando(false);
  return (
    <nav aria-label={label} className={cn("flex w-full flex-col gap-3", className)}>
      {items.length === 0 ? (
        <p className="px-1 text-body-sm text-ink-muted">{emptyText}</p>
      ) : (
        <ul className="m-0 flex list-none flex-col gap-1 p-0">
          {items.map((item) => {
            const ativa = item.id === activeId;
            return (
              <li
                key={item.id}
                className={cn(
                  "relative flex items-center gap-1 rounded-md border border-transparent",
                  "hover:bg-surface-raised",
                  ativa &&
                    "bg-accent-wash inset-ring inset-ring-accent-line hover:bg-accent-wash before:absolute before:inset-y-0 before:left-0 before:w-0.75 before:rounded-l-md before:bg-accent",
                )}
              >
                <button
                  type="button"
                  onClick={() => onSelect(item.id)}
                  aria-current={ativa ? "true" : undefined}
                  className="flex min-w-0 flex-1 cursor-pointer flex-col gap-0.5 rounded-md bg-transparent px-3 py-2 text-left focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-focus-ring"
                >
                  <span
                    className={cn(
                      "truncate text-body-sm",
                      ativa ? "font-semibold text-accent-ink" : "text-ink",
                    )}
                  >
                    {item.title}
                  </span>
                  <span className="truncate text-caption text-ink-muted">{item.subtitle}</span>
                </button>
                <IconButton
                  icon="trashFill"
                  label={`Apagar a conversa: ${item.title}`}
                  onClick={() => onDelete(item.id)}
                  className="mr-1 size-7.5"
                />
              </li>
            );
          })}
        </ul>
      )}
      {onDeleteAll && items.length > 0 ? (
        confirmando ? (
          <div
            role="group"
            aria-label="Confirmar"
            className="flex flex-col gap-2 rounded-md bg-surface-raised p-3 text-body-sm text-ink-soft"
          >
            <span>Apagar todas as conversas? Isso não tem volta.</span>
            <span className="flex gap-2">
              <Button
                size="sm"
                variant="secondary"
                onClick={() => {
                  setConfirmando(false);
                  onDeleteAll();
                }}
              >
                Apagar todas
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setConfirmando(false)}>
                Cancelar
              </Button>
            </span>
          </div>
        ) : (
          <Button
            size="sm"
            variant="ghost"
            className="self-start"
            onClick={() => setConfirmando(true)}
          >
            Apagar todas
          </Button>
        )
      ) : null}
    </nav>
  );
}
