"use client";

import { cn, Icon } from "@soccer-hub/design-system";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ativo, BARRA_DO_CELULAR } from "./itens";

/** A navegação do celular, fixa embaixo; some na tela grande, onde fica a lateral. */
export function BarraDoCelular() {
  const caminho = usePathname();
  return (
    <nav
      aria-label="Navegação"
      className="fixed inset-x-0 bottom-0 z-10 grid grid-cols-5 border-t border-line bg-surface-sunken lg:hidden"
    >
      {BARRA_DO_CELULAR.map((item) => {
        const atual = ativo(item.href, caminho);
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={atual ? "page" : undefined}
            className={cn(
              "flex min-h-14 flex-col items-center justify-center gap-1 text-caption",
              atual ? "text-accent-ink" : "text-ink-muted",
            )}
          >
            <Icon name={item.icon} size={20} />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
