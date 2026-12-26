import type { ReactNode } from "react";

/** A list of names and values. */
export function Properties({ children }: { children: ReactNode }) {
  return <dl>{children}</dl>;
}

export function Property({ name, children }: { name: string; children: ReactNode }) {
  return (
    <div className="flex justify-between gap-6 border-b border-line py-2">
      <dt className="shrink-0 text-muted">{name}</dt>
      <dd className="min-w-0 text-right font-medium break-words">{children}</dd>
    </div>
  );
}
