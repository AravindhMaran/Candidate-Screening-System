import { ArrowLeft } from "lucide-react";
import type { ComponentProps } from "react";
import { Link } from "react-router";

export function BackLink({ children, ...props }: ComponentProps<typeof Link>) {
  return (
    <Link
      {...props}
      className="focus-ring mb-0.5 flex w-fit items-center gap-1.5 rounded-sm text-sm text-link hover:underline"
    >
      <ArrowLeft aria-hidden="true" className="size-3.5 shrink-0" />
      {children}
    </Link>
  );
}
