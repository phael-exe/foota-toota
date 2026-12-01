import { cn } from "../lib/cn";
import { brancoLegivel } from "../lib/contraste";
import { iniciais } from "../lib/formato";

export interface TeamBadgeProps {
  name: string;
  /** A sigla do clube ("ARS"); sem ela, as iniciais do nome. */
  code?: string;
  /** A cor principal do clube. É dado do time, não token. */
  color?: string;
  size?: number;
  /** tile: o selo quadrado. shield: o escudo genérico. */
  shape?: "tile" | "shield";
  /** O escudo do clube: com ele, a imagem ocupa o lugar do selo, no mesmo tamanho. */
  crest?: string | null;
  showName?: boolean;
  /** Fora do leitor de tela, quando o nome já aparece ao lado (o card de partida, por exemplo). */
  decorative?: boolean;
  className?: string;
}

const TEXT = { ink: "text-ink", "on-team": "text-on-team", "on-team-dark": "text-on-team-dark" };
const FILL = { ink: "fill-ink", "on-team": "fill-on-team", "on-team-dark": "fill-on-team-dark" };

const SHIELD = "M20 1.5 37.5 7v14c0 11.2-7.6 19.4-17.5 23.5C10.1 40.4 2.5 32.2 2.5 21V7L20 1.5Z";

export function TeamBadge({
  name,
  code = iniciais(name),
  color,
  size = 40,
  shape = "tile",
  crest,
  showName,
  decorative = showName,
  className,
}: TeamBadgeProps) {
  // Sem cor, o selo é neutro e a sigla segue o tema; com cor, branco ou preto, o que for legível.
  const sigla = !color ? "ink" : brancoLegivel(color) ? "on-team" : "on-team-dark";
  const nome = decorative ? { "aria-hidden": true } : { role: "img", "aria-label": name };
  const mark = crest ? (
    // A caixa é a do selo (o escudo genérico é mais alto); a imagem cabe nela sem distorcer.
    <img
      src={crest}
      alt={decorative ? "" : name}
      width={size}
      height={shape === "shield" ? Math.round(size * 1.14) : size}
      loading="lazy"
      className={cn("block flex-none object-contain", !showName && className)}
    />
  ) : shape === "shield" ? (
    <svg
      {...nome}
      width={size}
      height={size * 1.14}
      viewBox="0 0 40 46"
      className={cn("block flex-none", !showName && className)}
    >
      <path d={SHIELD} fill={color ?? "var(--ds-surface-raised)"} />
      <path d={SHIELD} fill="none" strokeWidth={1.5} className="stroke-line-strong" />
      <text
        x={20}
        y={26.5}
        textAnchor="middle"
        className={cn("font-bold tracking-[0.02em]", FILL[sigla])}
        style={{ fontSize: code.length > 3 ? 9 : 11 }}
      >
        {code}
      </text>
    </svg>
  ) : (
    <span
      {...nome}
      className={cn(
        "inline-grid flex-none place-items-center rounded-md bg-surface-raised font-bold tracking-[0.02em]",
        "inset-ring inset-ring-line-strong",
        TEXT[sigla],
        !showName && className,
      )}
      style={{
        width: size,
        height: size,
        background: color,
        fontSize: Math.round(size * (code.length > 3 ? 0.26 : 0.32)),
      }}
    >
      {code}
    </span>
  );

  if (!showName) return mark;
  return (
    <span className={cn("flex min-w-0 items-center gap-2.5", className)}>
      {mark}
      <span className="text-title-sm">{name}</span>
    </span>
  );
}
