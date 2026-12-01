import type { SelectHTMLAttributes } from "react";
import { cn } from "../lib/cn";
import { Icon } from "./Icon";

export interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, "children"> {
  /** O nome do seletor para o leitor de tela (o rótulo visível, quando houver, é do consumidor). */
  label: string;
  options: readonly { value: string; label: string }[];
}

/**
 * O seletor dos filtros: fundo `surface-raised`, borda fina e o chevron. Por dentro é o `<select>`
 * nativo, que já traz o teclado, o leitor de tela e a lista do sistema no celular.
 */
export function Select({ label, options, className, ...rest }: SelectProps) {
  return (
    <span className={cn("relative inline-flex", className)}>
      <select
        aria-label={label}
        {...rest}
        className={cn(
          "h-9.5 w-full cursor-pointer appearance-none rounded-md border border-line bg-surface-raised py-0 pr-9 pl-3.5 text-body-sm whitespace-nowrap text-ink-soft",
          "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring",
        )}
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      <Icon
        name="chevronDown"
        size={15}
        className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-ink-soft"
      />
    </span>
  );
}
