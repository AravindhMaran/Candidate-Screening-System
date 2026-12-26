import { useQuery } from "@tanstack/react-query";
import { Users } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";

import { BackLink } from "@/components/BackLink";
import { Empty } from "@/components/Empty";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { Segmented } from "@/components/Segmented";
import { ShowDeleted } from "@/components/ShowDeleted";
import { candidatesQuery, type MatchFilter } from "@/features/candidates/api/candidates";
import { CandidatesTable } from "@/features/candidates/components/CandidatesTable";
import { adminOpeningQuery } from "@/features/openings/api/adminOpenings";

const filters: { value: MatchFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "matched", label: "Matched" },
  { value: "unmatched", label: "Not matched" },
];

export function CandidatesPage() {
  const { openingId = "" } = useParams();
  const [filter, setFilter] = useState<MatchFilter>("all");
  const [showDeleted, setShowDeleted] = useState(false);
  const opening = useQuery(adminOpeningQuery(openingId));
  const { data, isPending, error, refetch } = useQuery(candidatesQuery(openingId, filter));
  const visible = data?.filter((candidate) => showDeleted || candidate.is_active);

  return (
    <Page
      title={opening.data ? `Candidates for ${opening.data.title}` : "Candidates"}
      back={
        <BackLink to="/admin/openings" state={{ openingId: Number(openingId) }}>
          All openings
        </BackLink>
      }
    >
      <PageBody>
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <Segmented label="Skill match" value={filter} options={filters} onChange={setFilter} />
          <ShowDeleted checked={showDeleted} onChange={setShowDeleted} />
        </div>
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
        {visible &&
          !error &&
          (visible.length > 0 ? (
            <CandidatesTable candidates={visible} />
          ) : (
            <Empty icon={Users}>
              {filter === "all"
                ? "No candidates to show. People appear here as soon as they apply."
                : "No candidates to show with this filter."}
            </Empty>
          ))}
      </PageBody>
    </Page>
  );
}
