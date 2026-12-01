import type { ElementType, ReactNode } from "react";
import { cn } from "../lib/cn";
import { Avatar } from "./Avatar";
import { Icon } from "./Icon";
import { TeamBadge } from "./TeamBadge";
import type { IconName } from "./icons";

export interface SidebarItem {
  label: string;
  href: string;
  icon?: IconName;
  active?: boolean;
  badge?: ReactNode;
}

export interface SidebarGroup {
  label?: string;
  items: readonly SidebarItem[];
}

export interface SidebarProps {
  groups: readonly SidebarGroup[];
  /**
   * Quem está usando, no rodapé; `action` é o botão ao lado (sair, entrar) e `team`, o time do
   * coração, que vai em selo ao lado do nome.
   */
  user?: {
    name: string;
    role?: string;
    src?: string | null;
    action?: ReactNode;
    team?: { name: string; code?: string; crest?: string | null };
  };
  label?: string;
  /** O componente de link (o `Link` do Next, por exemplo); por padrão, `<a>`. */
  linkAs?: ElementType;
  /** Só os ícones: o nome de cada item fica para o leitor de tela e para a dica do mouse. */
  collapsed?: boolean;
  className?: string;
}

export function Sidebar({
  groups,
  user,
  label = "Navegação principal",
  linkAs: Link = "a",
  collapsed = false,
  className,
}: SidebarProps) {
  return (
    <nav
      aria-label={label}
      className={cn(
        "flex min-h-140 flex-col justify-between gap-8 border-r border-line bg-surface-sunken px-3 pt-5 pb-3",
        collapsed ? "w-17" : "w-62",
        className,
      )}
    >
      <div className="flex flex-col gap-4.5">
        {groups.map((grupo, i) => (
          <div key={i} className="flex flex-col gap-0.5">
            {grupo.label && !collapsed ? (
              <p className="px-3 pb-1.5 text-label font-normal tracking-normal text-ink-faint">
                {grupo.label}
              </p>
            ) : null}
            {grupo.items.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                aria-current={item.active ? "page" : undefined}
                title={collapsed ? item.label : undefined}
                className={cn(
                  "relative flex h-9.5 items-center gap-2.5 rounded-md px-3 text-body-sm text-ink-soft no-underline",
                  collapsed && "justify-center px-0",
                  "hover:bg-surface-raised hover:text-ink",
                  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring",
                  // O item ativo: oliva, com o fio limão à esquerda.
                  item.active &&
                    "bg-accent-wash font-semibold text-accent-ink inset-ring inset-ring-accent-line hover:bg-accent-wash hover:text-accent-ink before:absolute before:inset-y-0 before:left-0 before:w-0.75 before:rounded-l-md before:bg-accent",
                )}
              >
                <Icon name={item.icon ?? "grid"} size={17} />
                <span className={cn(collapsed && "sr-only")}>{item.label}</span>
                {item.badge != null && !collapsed ? (
                  <span className="ml-auto grid h-4.5 min-w-4.5 place-items-center rounded-pill bg-accent px-1.25 text-micro leading-5 text-on-accent">
                    {item.badge}
                  </span>
                ) : null}
              </Link>
            ))}
          </div>
        ))}
      </div>
      {user ? (
        <div
          className={cn(
            "flex items-center gap-2.5 rounded-lg border border-line bg-surface p-2.5",
            collapsed && "flex-col px-1",
          )}
        >
          <Avatar name={user.name} src={user.src} size={32} decorative={!collapsed} />
          <span className={cn("flex min-w-0 flex-1 flex-col", collapsed && "sr-only")}>
            <span className="flex min-w-0 items-center gap-1.5 text-body-sm font-medium text-ink">
              <span className="truncate">{user.name}</span>
              {user.team ? (
                <TeamBadge
                  name={user.team.name}
                  code={user.team.code}
                  crest={user.team.crest}
                  size={18}
                />
              ) : null}
            </span>
            {user.role ? <span className="text-caption text-ink-muted">{user.role}</span> : null}
          </span>
          {user.action}
        </div>
      ) : null}
    </nav>
  );
}
