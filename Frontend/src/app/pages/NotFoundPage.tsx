import { FileQuestion } from "lucide-react";

import { Brand } from "@/components/Brand";
import { ButtonLink } from "@/components/Button";
import { CenterPanel } from "@/components/Page";
import { ThemeToggle } from "@/components/ThemeToggle";

export function NotFoundPage() {
  return (
    <main>
      <div className="gutter flex h-[3.3125rem] items-center justify-between border-b border-line bg-bar">
        <Brand />
        <ThemeToggle />
      </div>
      <CenterPanel>
        <FileQuestion aria-hidden="true" className="mb-3 size-6 text-muted" />
        <h1 className="page-title">Page not found</h1>
        <p className="mt-1 mb-6 text-muted">
          The address may be wrong, or the page may have been removed.
        </p>
        <ButtonLink to="/">Go to the home page</ButtonLink>
      </CenterPanel>
    </main>
  );
}
