import type { ReactNode } from "react";

interface PageProps {
  title: string;
  /** A BackLink to the page above this one. */
  back?: ReactNode;
  /** One short line under the title. */
  note?: ReactNode;
  /** Buttons, with the main one first. */
  actions?: ReactNode;
  children: ReactNode;
}

/** The strip with the title and actions, and the page below it. */
export function Page({ title, back, note, actions, children }: PageProps) {
  return (
    <>
      <header className="gutter flex shrink-0 flex-wrap items-center justify-between gap-x-6 gap-y-3 border-b border-line bg-surface py-3.5">
        <div className="min-w-0">
          {back}
          <h1 className="page-title">{title}</h1>
          {note && <p className="text-sm break-words text-muted">{note}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-1.5">{actions}</div>}
      </header>
      {children}
    </>
  );
}

/** The usual place for a page's content: one pane, as wide as the window. */
export function PageBody({ children }: { children: ReactNode }) {
  return <div className="gutter flex-1 space-y-5 bg-surface py-5">{children}</div>;
}

/** For a page that says one thing: a panel in the middle, not a line of text in a corner. */
export function CenterPanel({ children }: { children: ReactNode }) {
  return (
    <div className="flex-1 px-4 py-6 sm:py-14">
      <section className="mx-auto w-full max-w-xl rounded-lg border border-line bg-surface p-5 sm:p-8">
        {children}
      </section>
    </div>
  );
}
