import { ProgressFunnel } from "@/features/dashboard/components/ProgressFunnel";
import type { Totals } from "@/features/dashboard/types";

interface OpeningProgressProps {
  /** Missing while loading, and if loading failed. */
  totals?: Totals;
  isPending: boolean;
  onRetry: () => void;
}

/** How far the candidates of one opening got. */
export function OpeningProgress({ totals, isPending, onRetry }: OpeningProgressProps) {
  if (isPending) return <p className="mt-1 text-muted">Loading…</p>;
  if (!totals) {
    return (
      <p className="mt-1 text-muted">
        The numbers could not be loaded.{" "}
        <button
          type="button"
          onClick={onRetry}
          className="focus-ring cursor-pointer rounded-sm text-link hover:underline"
        >
          Try again
        </button>
      </p>
    );
  }
  if (totals.applications === 0) {
    return (
      <p className="mt-2 rounded-md border border-line bg-sunken px-4 py-3.5 text-muted">
        Nobody has applied yet. Results appear here after the first application.
      </p>
    );
  }
  return <ProgressFunnel totals={totals} />;
}
