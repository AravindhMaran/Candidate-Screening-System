import type { ComponentProps } from "react";
import { Link } from "react-router";

const styles = {
  primary: "border-brand bg-brand text-on-brand hover:border-brand-dark hover:bg-brand-dark",
  secondary: "border-edge bg-control text-ink hover:bg-hover",
  danger: "border-danger bg-danger text-on-brand hover:border-danger-dark hover:bg-danger-dark",
};
type Variant = keyof typeof styles;

/** An icon inside a button only decorates its words, so mark it aria-hidden. */
function classes(variant: Variant, extra: string) {
  return `focus-ring inline-flex min-h-9 cursor-pointer items-center justify-center gap-2 rounded-md border px-3.5 py-1 text-sm font-semibold whitespace-nowrap disabled:cursor-not-allowed disabled:opacity-55 max-md:min-h-10 [&_svg]:size-4 [&_svg]:shrink-0 ${styles[variant]} ${extra}`;
}

interface ButtonProps extends ComponentProps<"button"> {
  variant?: Variant;
}

export function Button({ variant = "primary", className = "", ...props }: ButtonProps) {
  return <button type="button" className={classes(variant, className)} {...props} />;
}

interface ButtonLinkProps extends ComponentProps<typeof Link> {
  variant?: Variant;
}

/** Looks like a button, but opens another page. */
export function ButtonLink({ variant = "primary", className = "", ...props }: ButtonLinkProps) {
  return <Link className={classes(variant, className)} {...props} />;
}
