import { cn } from "../lib/cn";
import { pct } from "../lib/formato";

export interface InsightBar {
  /** De 0 a 1. */
  value: number;
  /** O texto depois da ponta; por padrão, a porcentagem. */
  text?: string;
  /** O que a barra é, para o leitor de tela. */
  label?: string;
  tone?: "accent" | "accent-700" | "accent-900";
}

export interface InsightBarsProps {
  items: readonly InsightBar[];
  title?: string;
  className?: string;
}

// A intensidade desce: limão, limão escuro, oliva.
const TONS = ["accent", "accent-700", "accent-900"] as const;
const FILL = {
  accent: "bg-accent inset-ring inset-ring-accent-edge",
  "accent-700": "bg-accent-700",
  "accent-900": "bg-accent-900",
};

export function InsightBars({ items, title, className }: InsightBarsProps) {
  return (
    <figure className={cn("flex w-full flex-col gap-6", className)}>
      {title ? (
        <figcaption className="self-start border-b-2 border-accent pr-8 pb-2.5 text-title font-normal tracking-[0.02em]">
          {title}
        </figcaption>
      ) : null}
      <div className="flex flex-col gap-1.5">
        {items.map((item, i) => (
          <div key={i} className="flex min-h-16 items-center gap-4">
            {/* A barra deixa espaço para o valor depois da ponta (18 passos da escala). */}
            <span
              className={cn(
                "block h-16 flex-none",
                FILL[item.tone ?? TONS[Math.min(i, 2)] ?? "accent"],
              )}
              style={{ width: `calc((100% - var(--spacing) * 18) * ${item.value})` }}
            />
            <span className="text-title tracking-[-0.01em] whitespace-nowrap">
              {item.text ?? pct(item.value)}
            </span>
            {item.label ? <span className="sr-only">{item.label}</span> : null}
          </div>
        ))}
      </div>
    </figure>
  );
}
