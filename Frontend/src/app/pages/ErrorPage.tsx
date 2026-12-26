import { CircleAlert, RotateCw } from "lucide-react";

import { Brand } from "@/components/Brand";
import { CenterPanel } from "@/components/Page";

/** Shown if a page crashes, instead of a blank screen. */
export function ErrorPage() {
  return (
    <main>
      <div className="gutter flex h-[3.3125rem] items-center border-b border-line bg-bar">
        <Brand />
      </div>
      <CenterPanel>
        <CircleAlert aria-hidden="true" className="mb-3 size-6 text-bad" />
        <h1 className="page-title">Something went wrong</h1>
        <p className="mt-1 text-muted">This page stopped working. Reloading usually fixes it.</p>
        {/* A normal link, not a router one, so everything starts again. */}
        <a
          href="/"
          className="focus-ring mt-6 inline-flex min-h-9 items-center gap-2 rounded-md bg-brand px-3.5 text-sm font-semibold text-on-brand hover:bg-brand-dark"
        >
          <RotateCw aria-hidden="true" className="size-4" />
          Reload the app
        </a>
      </CenterPanel>
    </main>
  );
}
