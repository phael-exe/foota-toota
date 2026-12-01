import { Fragment } from "react";
import { cn } from "../lib/cn";

export interface SectionHeaderProps {
  /** Uma linha por item: o título apertado em duas linhas da referência. */
  title: string | readonly string[];
  eyebrow?: string;
  description?: string;
  /** O título de capítulo, em caixa alta. */
  caps?: boolean;
  className?: string;
}

export function SectionHeader({
  title,
  eyebrow,
  description,
  caps,
  className,
}: SectionHeaderProps) {
  const linhas = typeof title === "string" ? title.split("\n") : title;
  return (
    <header
      className={cn(
        "grid w-full gap-6",
        description && "grid-cols-[minmax(0,1fr)_minmax(0,calc(var(--spacing)*75))] items-end",
        className,
      )}
    >
      <div className="flex flex-col gap-3.5">
        {eyebrow ? <p className="text-eyebrow text-accent-ink">{eyebrow}</p> : null}
        <h2 className={caps ? "text-display uppercase" : "text-title-xl"}>
          {linhas.map((linha, i) => (
            <Fragment key={i}>
              {i ? <br /> : null}
              {linha}
            </Fragment>
          ))}
        </h2>
      </div>
      {description ? (
        <p className="max-w-75 pb-1.5 text-body text-ink-muted">{description}</p>
      ) : null}
    </header>
  );
}
