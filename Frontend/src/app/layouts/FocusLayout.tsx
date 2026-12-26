import { Outlet } from "react-router";

import { Brand } from "@/components/Brand";
import { ThemeToggle } from "@/components/ThemeToggle";

/** For the quiz. It has no links, so nobody leaves the page by accident. */
export function FocusLayout() {
  return (
    <div className="flex min-h-dvh flex-col">
      <header className="gutter flex h-[3.3125rem] shrink-0 items-center justify-between gap-3 border-b border-line bg-bar">
        <Brand />
        <ThemeToggle />
      </header>
      <main className="flex min-w-0 flex-1 flex-col">
        <Outlet />
      </main>
    </div>
  );
}
