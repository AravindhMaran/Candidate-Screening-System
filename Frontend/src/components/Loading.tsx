import { LoaderCircle } from "lucide-react";

export function Loading() {
  return (
    <div role="status" className="flex items-center gap-2.5 py-2 text-muted">
      <LoaderCircle aria-hidden="true" className="size-4 motion-safe:animate-spin" />
      Loading…
    </div>
  );
}
