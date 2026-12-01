import type { ReactNode } from "react";
import { cn } from "../lib/cn";

export interface StatBandItem {
  value: ReactNode;
  title: string;
  description?: string;
  /** "ink": o número sem o limão (os empates do confronto). */
  tone?: "accent" | "ink";
}

export interface StatBandProps {
  items: readonly StatBandItem[];
  className?: string;
}

/** A faixa de números: células iguais separadas por linhas verticais. */
export function StatBand({ items, className }: StatBandProps) {
  return (
    <div
      className={cn(
        "grid w-full auto-cols-[minmax(0,1fr)] grid-flow-col overflow-hidden rounded-2xl border border-line",
        className,
      )}
    >
      {items.map((item, i) => (
        <div
          key={i}
          className="flex flex-col gap-6 border-l border-line px-8 py-10 first:border-l-0"
        >
          <span className={cn("text-number-lg", item.tone !== "ink" && "text-accent-ink")}>
            {item.value}
          </span>
          <span className="flex flex-col gap-1">
            <span className="text-title-sm">{item.title}</span>
            {item.description ? (
              <span className="text-body-sm text-ink-muted">{item.description}</span>
            ) : null}
          </span>
        </div>
      ))}
    </div>
  );
}
