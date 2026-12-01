import type { ReactNode } from "react";
import { cn } from "../lib/cn";

export interface InfoItem {
  label: string;
  value: ReactNode;
}

export interface InfoListProps {
  items: readonly InfoItem[];
  title?: string;
  /** Em quantas colunas os itens se distribuem. */
  columns?: number;
  className?: string;
}

/** A lista de informação: rótulo pequeno e o valor embaixo, empilhados. */
export function InfoList({ items, title, columns, className }: InfoListProps) {
  return (
    <section
      className={cn(
        "flex w-full flex-col gap-4 rounded-lg border border-line bg-surface p-5",
        className,
      )}
    >
      {title ? <h3 className="text-title-sm">{title}</h3> : null}
      <dl
        className="grid gap-4"
        style={columns ? { gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` } : undefined}
      >
        {items.map((item, i) => (
          <div key={i} className="flex flex-col gap-0.75">
            <dt className="text-caption text-ink-muted">{item.label}</dt>
            <dd className="text-body">{item.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
