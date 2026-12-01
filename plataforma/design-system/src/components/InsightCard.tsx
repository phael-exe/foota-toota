import type { ReactNode } from "react";
import { cn } from "../lib/cn";

export interface InsightCardProps {
  label?: string;
  children: ReactNode;
  className?: string;
}

/** O card limão cheio: o rótulo em caixa alta e uma frase grande. */
export function InsightCard({ label, children, className }: InsightCardProps) {
  return (
    <section
      className={cn(
        "flex flex-col gap-6 rounded-2xl bg-accent px-8 pt-10 pb-12 text-on-accent inset-ring inset-ring-accent-edge",
        className,
      )}
    >
      {label ? <p className="text-kicker uppercase">{label}</p> : null}
      <p className="text-title-lg">{children}</p>
    </section>
  );
}
