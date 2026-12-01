import type { ReactNode } from "react";
import { cn } from "../lib/cn";
import { Icon } from "./Icon";
import type { IconName } from "./icons";

export interface NoticeProps {
  title?: string;
  children: ReactNode;
  icon?: IconName;
  className?: string;
}

/** A nota de regra, em oliva com o anel limão. Erro vai no Alert. */
export function Notice({ title, children, icon = "ring", className }: NoticeProps) {
  return (
    <div
      role="note"
      className={cn(
        "flex w-full items-start gap-3 rounded-lg bg-accent-wash px-4 py-3.5 inset-ring inset-ring-accent-line",
        className,
      )}
    >
      <Icon name={icon} size={18} className="mt-px text-accent-ink" />
      <p className="text-body-sm text-ink-soft">
        {title ? <strong className="font-medium text-ink">{title}: </strong> : null}
        {children}
      </p>
    </div>
  );
}
