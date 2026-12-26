import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

const colors = {
  green: "text-good",
  blue: "text-link",
  amber: "text-warn",
  red: "text-bad",
  grey: "text-muted",
};

export type BadgeColor = keyof typeof colors;

interface BadgeProps {
  color: BadgeColor;
  /** Always shown with the words, so a status never depends on colour alone. */
  icon: LucideIcon;
  children: ReactNode;
}

/** A status: an icon and a word. */
export function Badge({ color, icon: Icon, children }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center align-bottom gap-1.5 text-sm font-semibold whitespace-nowrap ${colors[color]}`}
    >
      <Icon aria-hidden="true" className="size-3.5 shrink-0" />
      {children}
    </span>
  );
}
