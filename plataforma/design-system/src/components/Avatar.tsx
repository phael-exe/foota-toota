import { cn } from "../lib/cn";
import { iniciais } from "../lib/formato";

export interface AvatarProps {
  /** O nome da pessoa: vira o nome acessível e as iniciais. */
  name: string;
  /** As iniciais, quando as do nome não servem (uma empresa, por exemplo). */
  initials?: string;
  /** Foto; sem ela, as iniciais. */
  src?: string | null;
  size?: number;
  shape?: "circle" | "square";
  /** Fora do leitor de tela, quando o nome já aparece ao lado. */
  decorative?: boolean;
  className?: string;
}

export function Avatar({
  name,
  initials,
  src,
  size = 36,
  shape = "circle",
  decorative,
  className,
}: AvatarProps) {
  return (
    <span
      {...(decorative ? { "aria-hidden": true } : { role: "img", "aria-label": name })}
      className={cn(
        "relative inline-grid flex-none place-items-center leading-[normal] font-semibold tracking-[0.01em]",
        "text-accent-ink inset-ring inset-ring-accent-line",
        "bg-radial-[circle_at_35%_25%] from-accent-soft to-accent-wash to-85%",
        shape === "square" ? "rounded-md" : "rounded-pill",
        className,
      )}
      style={{
        width: size,
        height: size,
        fontSize: Math.round(size * 0.36),
      }}
    >
      {src ? (
        <img src={src} alt="" className="size-full rounded-[inherit] object-cover" />
      ) : (
        initials || iniciais(name)
      )}
    </span>
  );
}
