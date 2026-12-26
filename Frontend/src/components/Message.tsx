import { CircleAlert, CircleCheck, Info, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";

const kinds = {
  error: { icon: CircleAlert, style: "border-bad/35 bg-bad-soft", iconStyle: "text-bad" },
  warning: { icon: TriangleAlert, style: "border-warn/35 bg-warn-soft", iconStyle: "text-warn" },
  success: { icon: CircleCheck, style: "border-good/35 bg-good-soft", iconStyle: "text-good" },
  info: { icon: Info, style: "border-line bg-sunken", iconStyle: "text-link" },
};

export function Message({ kind, children }: { kind: keyof typeof kinds; children: ReactNode }) {
  const { icon: Icon, style, iconStyle } = kinds[kind];
  return (
    <div
      role={kind === "error" ? "alert" : kind === "success" ? "status" : undefined}
      className={`flex gap-2.5 rounded-md border px-3.5 py-2.5 text-sm ${style}`}
    >
      <Icon aria-hidden="true" className={`mt-0.5 size-4 shrink-0 ${iconStyle}`} />
      <div className="min-w-0 flex-1 break-words">{children}</div>
    </div>
  );
}
