import { cn } from "../lib/cn";

/** Vitória, empate e derrota. */
export type FormResult = "V" | "E" | "D";

export interface FormGuideProps {
  /** Do jogo mais antigo ao mais recente. */
  results: readonly FormResult[];
  size?: "md" | "sm";
  /** O começo do nome acessível ("Últimos jogos do Arsenal"). */
  label?: string;
  className?: string;
}

const NOME: Record<FormResult, string> = { V: "vitória", E: "empate", D: "derrota" };

// A letra aparece sempre: a cor reforça, não carrega sozinha. Derrota é só contorno e letra.
const RESULTADO: Record<FormResult, string> = {
  V: "bg-accent text-on-accent inset-ring-accent-edge",
  E: "bg-surface-raised text-ink-soft inset-ring-line-strong",
  D: "bg-transparent text-danger-ink inset-ring-danger-ink",
};

export function FormGuide({
  results,
  size = "md",
  label = "Últimos jogos",
  className,
}: FormGuideProps) {
  return (
    <span
      role="img"
      aria-label={`${label}: ${results.map((r) => NOME[r]).join(", ")}`}
      className={cn("inline-flex gap-1", className)}
    >
      {results.map((r, i) => (
        <span
          key={i}
          aria-hidden
          className={cn(
            "grid place-items-center rounded-xs leading-none inset-ring",
            size === "sm" ? "size-5 text-micro" : "size-6 text-caption font-bold",
            RESULTADO[r],
          )}
        >
          {r}
        </span>
      ))}
    </span>
  );
}
