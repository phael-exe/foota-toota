import type { AnchorHTMLAttributes, ButtonHTMLAttributes } from "react";
import { cn } from "../lib/cn";
import { Icon } from "./Icon";
import type { IconName } from "./icons";

interface IconButtonBase {
  icon: IconName;
  /** O nome do botão, obrigatório: o ícone sozinho não diz nada ao leitor de tela. */
  label: string;
  variant?: "ghost" | "outline" | "solid";
  className?: string;
}

type ComoBotao = IconButtonBase &
  Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children" | keyof IconButtonBase> & {
    href?: undefined;
  };
/** Com href vira link: a navegação continua sendo do navegador (o login, por exemplo). */
type ComoLink = IconButtonBase &
  Omit<AnchorHTMLAttributes<HTMLAnchorElement>, "children" | keyof IconButtonBase> & {
    href: string;
  };

export type IconButtonProps = ComoBotao | ComoLink;

const VARIANTE = {
  ghost: "",
  outline: "border-line-strong",
  solid: "border-accent-edge bg-accent text-on-accent hover:bg-accent-hover hover:text-on-accent",
};

export function IconButton(props: IconButtonProps) {
  const { icon, label, variant = "ghost", className } = props;
  const classes = cn(
    "inline-grid size-8.5 flex-none cursor-pointer place-items-center rounded-md border border-transparent",
    "bg-transparent text-ink-muted hover:bg-surface-raised hover:text-ink",
    "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring",
    VARIANTE[variant],
    className,
  );
  if (props.href !== undefined) {
    const { icon: _i, label: _l, variant: _v, className: _c, ...rest } = props;
    return (
      <a aria-label={label} title={label} {...rest} className={classes}>
        <Icon name={icon} size={18} />
      </a>
    );
  }
  const { icon: _i, label: _l, variant: _v, className: _c, ...rest } = props;
  return (
    <button type="button" aria-label={label} title={label} {...rest} className={classes}>
      <Icon name={icon} size={18} />
    </button>
  );
}
