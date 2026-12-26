import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

interface EmptyProps {
  icon: LucideIcon;
  /** What is missing, and what to do about it. */
  children: ReactNode;
  action?: ReactNode;
}

/** Shown where a list would be, when there is nothing to list. */
export function Empty({ icon: Icon, children, action }: EmptyProps) {
  return (
    <div className="flex flex-col items-center gap-4 rounded-lg border border-line bg-sunken px-6 py-12 text-center text-muted">
      <Icon aria-hidden="true" className="size-6" strokeWidth={1.5} />
      <p className="max-w-sm">{children}</p>
      {action}
    </div>
  );
}
