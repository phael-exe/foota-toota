import type { AnchorHTMLAttributes, ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "../lib/cn";
import { Icon } from "./Icon";
import type { IconName } from "./icons";

export type ButtonVariant = "primary" | "accent" | "secondary" | "ghost" | "soft";
/** sm: o retângulo de cantos 8px das telas. md e lg: a pílula das páginas. */
export type ButtonSize = "sm" | "md" | "lg";

interface ButtonBase {
  variant?: ButtonVariant;
  size?: ButtonSize;
  icon?: IconName;
  iconEnd?: IconName;
  /** Ocupa a largura toda. */
  block?: boolean;
  className?: string;
  children?: ReactNode;
}

type AsButton = ButtonBase &
  Omit<ButtonHTMLAttributes<HTMLButtonElement>, keyof ButtonBase> & { href?: undefined };
/** Com href vira link: a navegação continua sendo do navegador (o login, por exemplo). */
type AsLink = ButtonBase &
  Omit<AnchorHTMLAttributes<HTMLAnchorElement>, keyof ButtonBase> & { href: string };

export type ButtonProps = AsButton | AsLink;

const SIZE: Record<ButtonSize, string> = {
  sm: "h-7.5 gap-1.5 rounded-sm px-3 text-button-sm",
  md: "h-11 gap-2 rounded-pill px-5.5 text-button",
  lg: "h-15 gap-4 rounded-pill px-7.5 text-button-lg",
};

const VARIANT: Record<ButtonVariant, string> = {
  primary: "border-accent-edge bg-accent text-on-accent hover:bg-accent-hover",
  accent: "border-accent-line-strong bg-transparent text-accent-ink hover:bg-accent-wash",
  secondary: "border-line-strong bg-transparent text-ink hover:bg-surface-raised",
  ghost: "bg-transparent text-ink-soft hover:bg-surface-raised hover:text-ink",
  soft: "border-accent-line bg-accent-soft text-accent-ink",
};

export function Button(props: ButtonProps) {
  const { variant = "primary", size = "md", icon, iconEnd, block, className, children } = props;
  const glyph = size === "sm" ? 14 : 18;
  const classes = cn(
    "inline-flex cursor-pointer items-center justify-center border border-transparent whitespace-nowrap",
    "transition-[background-color,color,border-color] duration-150 ease-[ease] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring",
    "disabled:cursor-not-allowed disabled:opacity-45",
    SIZE[size],
    VARIANT[variant],
    block && "w-full",
    className,
  );
  const content = (
    <>
      {icon ? <Icon name={icon} size={glyph} /> : null}
      <span>{children}</span>
      {iconEnd ? <Icon name={iconEnd} size={glyph} /> : null}
    </>
  );

  if (props.href !== undefined) {
    const { variant: _v, size: _s, icon: _i, iconEnd: _e, block: _b, ...rest } = props;
    return (
      <a {...rest} className={classes}>
        {content}
      </a>
    );
  }
  const { variant: _v, size: _s, icon: _i, iconEnd: _e, block: _b, ...rest } = props;
  return (
    <button type="button" {...rest} className={classes}>
      {content}
    </button>
  );
}
