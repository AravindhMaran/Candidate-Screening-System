import { useQuery } from "@tanstack/react-query";
import { LogOut, type LucideIcon } from "lucide-react";
import { Link, Outlet, useLocation } from "react-router";

import { Brand } from "@/components/Brand";
import { Message } from "@/components/Message";
import { ThemeToggle } from "@/components/ThemeToggle";
import { currentUserQuery } from "@/features/auth/api/auth";
import { useSignOut } from "@/features/auth/hooks/useSignOut";

interface AppLayoutProps {
  /** `also` is the start of another address that belongs to the same tab. */
  links: { to: string; label: string; icon: LucideIcon; also?: string }[];
}

/** The bar at the top and the page below it. */
export function AppLayout({ links }: AppLayoutProps) {
  const { data: user } = useQuery(currentUserQuery);
  const signOut = useSignOut();
  const { pathname } = useLocation();
  const isIn = (start?: string) => pathname === start || pathname.startsWith(`${start}/`);

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="gutter flex flex-wrap items-center gap-x-7 border-b border-line bg-bar max-lg:py-2 lg:h-[3.3125rem]">
        <Brand />
        <nav
          aria-label="Main"
          className="flex gap-0.5 max-lg:order-last max-lg:-mx-1.5 max-lg:mt-1.5 max-lg:w-[calc(100%+0.75rem)] max-lg:overflow-x-auto max-lg:p-0.5"
        >
          {links.map(({ to, label, icon: Icon, also }) => (
            <Link
              key={to}
              to={to}
              aria-current={isIn(to) || isIn(also) ? "page" : undefined}
              className="flex min-h-8.5 items-center gap-2 rounded-md px-3 text-sm font-semibold whitespace-nowrap text-muted hover:bg-hover hover:text-ink focus-visible:outline-2 focus-visible:outline-link aria-[current=page]:bg-brand aria-[current=page]:text-on-brand max-lg:min-h-9.5 max-lg:flex-auto max-lg:justify-center max-sm:gap-1.5 max-sm:px-1.5"
            >
              <Icon aria-hidden="true" className="size-4 shrink-0" />
              {label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-0.5 text-sm">
          <span className="mr-2 max-w-60 truncate text-muted max-sm:hidden">{user?.full_name}</span>
          <ThemeToggle />
          <button
            type="button"
            aria-label="Sign out"
            title="Sign out"
            disabled={signOut.isPending}
            onClick={() => signOut.mutate()}
            className="focus-ring grid size-9 cursor-pointer place-items-center rounded-md text-muted hover:bg-hover hover:text-ink disabled:opacity-55"
          >
            <LogOut aria-hidden="true" className="size-4.5" />
          </button>
        </div>
      </header>
      <main className="flex min-w-0 flex-1 flex-col">
        {signOut.error && (
          <div className="gutter bg-surface pt-4">
            <Message kind="error">{signOut.error.message}</Message>
          </div>
        )}
        <Outlet />
      </main>
    </div>
  );
}
