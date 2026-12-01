import type { ReactNode } from "react";
import { cn } from "../lib/cn";

export interface TagProps {
  tone?: "neutral" | "accent";
  className?: string;
  children: ReactNode;
}

/** A tag contornada em caixa alta das páginas. */
export function Tag({ tone = "neutral", className, children }: TagProps) {
  return (
    <span
      className={cn(
        // 32px: a referência soma a borda aos 30px de altura (content-box).
        "inline-flex h-8 items-center rounded-pill border px-4 text-tag whitespace-nowrap uppercase",
        tone === "accent"
          ? "border-accent-line-strong text-accent-ink"
          : "border-line-strong text-ink-soft",
        className,
      )}
    >
      {children}
    </span>
  );
}
