import type { ReactNode } from "react";
import { cn } from "../lib/cn";

/**
 * accent: o normal (oliva). outline: o pendente. solid: o que acontece agora. neutral: o que saiu
 * de cena e os códigos. danger: só falha do sistema, nunca resultado de jogo.
 */
export type StatusChipTone = "accent" | "outline" | "solid" | "neutral" | "danger";

export interface StatusChipProps {
  tone?: StatusChipTone;
  /** O ponto pulsante do que acontece agora. */
  dot?: boolean;
  className?: string;
  children: ReactNode;
}

const TONE: Record<StatusChipTone, string> = {
  accent: "bg-accent-wash text-accent-ink inset-ring-accent-line",
  outline: "text-accent-ink inset-ring-accent-line-strong",
  solid: "bg-accent text-on-accent inset-ring-accent-edge",
  neutral: "bg-surface-raised text-ink-muted inset-ring-line",
  danger: "bg-danger-wash text-danger-ink inset-ring-danger-line",
};

export function StatusChip({ tone = "accent", dot, className, children }: StatusChipProps) {
  return (
    <span
      className={cn(
        "inline-flex h-5.5 items-center gap-1.5 rounded-pill px-2.5 whitespace-nowrap inset-ring",
        // O tamanho do rótulo, sem a caixa alta e sem o espaçamento dele.
        "text-label tracking-normal",
        TONE[tone],
        className,
      )}
    >
      {dot ? (
        <span
          aria-hidden
          className="size-1.5 rounded-pill bg-current animate-pulse motion-reduce:animate-none"
        />
      ) : null}
      {children}
    </span>
  );
}
