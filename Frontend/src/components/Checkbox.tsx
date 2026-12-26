import type { ComponentProps } from "react";

/** A checkbox with its label. */
export function Checkbox({ children, className = "", ...props }: ComponentProps<"input">) {
  return (
    <label className={`flex w-fit cursor-pointer items-center gap-2 text-sm ${className}`}>
      <input type="checkbox" className="focus-ring tick rounded-[0.1875rem]" {...props} />
      {children}
    </label>
  );
}
