import { ListFilter } from "lucide-react";

export function Brand() {
  return (
    <span className="flex items-center gap-2.5 font-bold tracking-tight whitespace-nowrap">
      <span
        aria-hidden="true"
        className="grid size-6.5 shrink-0 place-items-center rounded-md bg-brand text-on-brand"
      >
        <ListFilter className="size-4" />
      </span>
      Candidate Screening System
    </span>
  );
}
