import type { ReactNode } from "react";

/** The buttons of a long form. They stay in view at the bottom of the window. */
export function FormBar({ children }: { children: ReactNode }) {
  return (
    <div className="gutter sticky bottom-0 z-10 mt-auto flex justify-end gap-2 border-t border-line bg-bar py-3">
      {children}
    </div>
  );
}
