import type { ReactNode } from "react";
import { cn } from "../lib/cn";

export interface ChatComposerProps {
  /** O campo (um `<textarea>`) e o botão de enviar. */
  children: ReactNode;
  className?: string;
}

/**
 * A moldura do campo do chat: uma pílula elevada, que vira um retângulo de cantos largos quando o
 * texto cresce, com a borda que acende no foco. O `<textarea>` de dentro recebe o tipo e as cores
 * daqui, venha de onde vier (o web usa o do assistant-ui).
 */
export function ChatComposer({ children, className }: ChatComposerProps) {
  return (
    <div
      className={cn(
        "flex items-end gap-2 rounded-2xl bg-surface-raised py-2 pr-2 pl-4 inset-ring inset-ring-line",
        "focus-within:inset-ring-accent-line-strong",
        "[&_textarea]:max-h-48 [&_textarea]:min-h-10 [&_textarea]:min-w-0 [&_textarea]:flex-1",
        "[&_textarea]:resize-none [&_textarea]:bg-transparent [&_textarea]:px-1 [&_textarea]:py-2",
        "[&_textarea]:text-body [&_textarea]:text-ink [&_textarea]:outline-none",
        "[&_textarea]:placeholder:text-ink-faint",
        className,
      )}
    >
      {children}
    </div>
  );
}
