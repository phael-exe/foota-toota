import { cn } from "../lib/cn";
import { Icon } from "./Icon";
import type { IconName } from "./icons";

export interface IconTileProps {
  icon: IconName;
  size?: "sm" | "md" | "lg";
  /** Nome acessível; sem ele, o selo é decorativo. */
  label?: string;
  className?: string;
}

const LADO = { sm: 32, md: 44, lg: 52 };

/** O selo de ícone oliva, o detalhe que mais se repete na referência. */
export function IconTile({ icon, size = "md", label, className }: IconTileProps) {
  const lado = LADO[size];
  return (
    <span
      className={cn(
        "inline-grid flex-none place-items-center rounded-md bg-accent-wash text-accent-ink",
        "inset-ring inset-ring-accent-line",
        className,
      )}
      style={{ width: lado, height: lado }}
    >
      <Icon name={icon} size={Math.max(16, Math.round(lado * 0.45))} label={label} />
    </span>
  );
}
