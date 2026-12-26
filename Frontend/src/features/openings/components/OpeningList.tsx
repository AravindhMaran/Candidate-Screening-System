import { Badge } from "@/components/Badge";
import { isReady, statusOf } from "@/features/openings/components/openingStatus";
import type { AdminOpening } from "@/features/openings/types";

interface OpeningListProps {
  openings: AdminOpening[];
  /** The one shown beside the list. */
  shownId?: number;
  /** How many people applied for each opening. Missing until it has loaded. */
  applicationCounts: Map<number, number>;
  onSelect: (id: number) => void;
}

export function OpeningList({ openings, shownId, applicationCounts, onSelect }: OpeningListProps) {
  return (
    <ul className="border-y border-line">
      {openings.map((opening) => {
        const status = statusOf(opening);
        return (
          <li key={opening.id} className="not-first:border-t not-first:border-line">
            <button
              type="button"
              aria-current={opening.id === shownId ? "true" : undefined}
              onClick={() => onSelect(opening.id)}
              className="grid w-full cursor-pointer grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-0.5 px-4 py-3 text-left hover:bg-hover focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-link sm:px-6 lg:aria-[current=true]:bg-pick lg:aria-[current=true]:shadow-[inset_3px_0_var(--color-link)]"
            >
              <span className="font-semibold break-words">{opening.title}</span>
              <span>
                <Badge color={status.color} icon={status.icon}>
                  {status.label}
                </Badge>
              </span>
              <span className="col-span-2 text-sm text-muted">
                {summary(opening, applicationCounts.get(opening.id))}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

/** The one thing worth knowing before opening it. */
function summary(opening: AdminOpening, applied?: number): string {
  if (!opening.is_active) return "Can be restored";
  if (opening.status === "draft") {
    if (isReady(opening)) return "Ready to publish";
    return opening.question_count === 0 ? "Needs questions" : "Needs skills";
  }
  if (applied === undefined) return "\u00a0";
  return applied === 0 ? "No candidates yet" : `${applied} applied`;
}
