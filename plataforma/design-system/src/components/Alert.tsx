import type { ReactNode } from "react";
import { cn } from "../lib/cn";
import { Icon } from "./Icon";
import type { IconName } from "./icons";

export interface AlertProps {
  /** O que falhou. */
  title?: string;
  /** O que fazer agora. */
  children: ReactNode;
  /** Uma ação opcional, como "Tentar de novo". */
  action?: ReactNode;
  icon?: IconName;
  className?: string;
}

/** O aviso de erro: o único lugar com o vermelho em destaque, sempre com a frase do erro. */
export function Alert({ title, children, action, icon = "alert", className }: AlertProps) {
  return (
    <div
      role="alert"
      className={cn(
        "flex w-full items-start gap-3 rounded-lg bg-danger-wash px-4 py-3.5 inset-ring inset-ring-danger-line",
        className,
      )}
    >
      <Icon name={icon} size={18} className="mt-px text-danger-ink" />
      <div className="min-w-0">
        {title ? (
          <strong className="block text-body leading-5 font-semibold text-danger-ink">
            {title}
          </strong>
        ) : null}
        <p className="text-body-sm text-ink-soft">{children}</p>
      </div>
      {action ? <div className="ml-auto flex-none">{action}</div> : null}
    </div>
  );
}
