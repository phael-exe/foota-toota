import { Fragment, type ReactNode } from "react";
import { cn } from "../lib/cn";
import { Icon } from "./Icon";

export interface PageHeaderProps {
  /** O caminho até a página; o último item é a página atual. */
  breadcrumb?: readonly ReactNode[];
  date?: string;
  title?: string;
  subtitle?: string;
  actions?: ReactNode;
  className?: string;
}

/** O topo da tela: a trilha, a data, o título e as ações. */
export function PageHeader({
  breadcrumb = [],
  date,
  title,
  subtitle,
  actions,
  className,
}: PageHeaderProps) {
  return (
    <header className={cn("flex w-full flex-col gap-6", className)}>
      <div className="flex min-w-0 items-center justify-between gap-4">
        {breadcrumb.length ? (
          <nav aria-label="Trilha" className="flex min-w-0 items-center gap-1.5 text-body-sm">
            {breadcrumb.map((item, i) => (
              <Fragment key={i}>
                {i ? <span className="text-ink-faint">/</span> : null}
                <span className={i < breadcrumb.length - 1 ? "text-accent-ink" : "text-ink-soft"}>
                  {item}
                </span>
              </Fragment>
            ))}
          </nav>
        ) : (
          <span />
        )}
        {date ? (
          <span className="flex min-w-0 items-center gap-1.5 text-caption text-ink-muted">
            <Icon name="calendar" size={15} />
            {date}
          </span>
        ) : null}
      </div>
      {title ? (
        <div className="flex min-w-0 flex-wrap items-end justify-between gap-4">
          <div className="flex flex-col gap-1">
            <h1 className="text-title-lg">{title}</h1>
            {subtitle ? <p className="text-body-sm text-ink-muted">{subtitle}</p> : null}
          </div>
          {actions ? <div className="flex min-w-0 items-center gap-2">{actions}</div> : null}
        </div>
      ) : null}
    </header>
  );
}
