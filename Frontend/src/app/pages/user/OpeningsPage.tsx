import { useQuery } from "@tanstack/react-query";
import { Briefcase, ChevronRight } from "lucide-react";
import { Link } from "react-router";

import { Empty } from "@/components/Empty";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { openingsQuery } from "@/features/openings/api/openings";
import type { Opening } from "@/features/openings/types";

export function OpeningsPage() {
  const { data: openings, isPending, error, refetch } = useQuery(openingsQuery);

  return (
    <Page title="Job openings" note="Choose one to read about it and apply with your resume.">
      <PageBody>
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
        {openings?.length === 0 && (
          <Empty icon={Briefcase}>There are no openings right now. Please check back later.</Empty>
        )}
        {openings && openings.length > 0 && (
          <ul className="-mt-5">
            {openings.map((opening) => (
              <OpeningRow key={opening.id} opening={opening} />
            ))}
          </ul>
        )}
      </PageBody>
    </Page>
  );
}

function OpeningRow({ opening }: { opening: Opening }) {
  return (
    <li className="group relative -mx-4 grid grid-cols-1 gap-x-10 gap-y-2.5 border-b border-line px-4 py-5 hover:bg-sunken sm:-mx-6 sm:px-6 md:grid-cols-[minmax(0,44rem)_minmax(0,1fr)_auto]">
      <div className="min-w-0">
        <h2 className="text-[1.0625rem] leading-snug font-bold break-words">
          <Link
            to={`/openings/${opening.id}`}
            // The link covers the whole row.
            className="group-hover:text-link after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:-outline-offset-2 focus-visible:after:outline-link"
          >
            {opening.title}
          </Link>
        </h2>
        <p className="mt-1 line-clamp-2 max-w-[80ch] break-words text-muted">
          {opening.description}
        </p>
      </div>
      {opening.skills.length > 0 && (
        <p className="text-sm break-words">
          <span className="block text-muted">Skills</span>
          {opening.skills.map((skill) => skill.name).join(", ")}
        </p>
      )}
      <ChevronRight
        aria-hidden="true"
        className="hidden size-4.5 self-center text-muted group-hover:text-link md:col-start-3 md:block"
      />
    </li>
  );
}
