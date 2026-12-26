import { useQuery } from "@tanstack/react-query";
import { useLocation, useNavigate } from "react-router";

import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { statsQuery } from "@/features/dashboard/api/stats";
import { OpeningProgress } from "@/features/dashboard/components/OpeningProgress";
import { adminOpeningsQuery } from "@/features/openings/api/adminOpenings";
import { OpeningsView } from "@/features/openings/components/OpeningsView";

export function AdminOpeningsPage() {
  const { data: openings, isPending, error, refetch } = useQuery(adminOpeningsQuery);
  const stats = useQuery(statsQuery);
  const navigate = useNavigate();
  // Kept with the history entry, not in the address, so Back returns to the same opening.
  const { state } = useLocation() as { state: { openingId?: number } | null };
  const selectedId = state?.openingId;
  const rows = stats.data?.openings ?? [];

  if (!openings) {
    return (
      <Page title="Job openings">
        <PageBody>
          {isPending && <Loading />}
          {error && <LoadError error={error} onRetry={refetch} />}
        </PageBody>
      </Page>
    );
  }
  return (
    <OpeningsView
      openings={openings}
      selectedId={selectedId}
      onSelect={(openingId) =>
        // The first choice adds a history entry, so on a phone Back returns to the list.
        navigate("/admin/openings", {
          replace: selectedId !== undefined,
          state: openingId === undefined ? null : { openingId },
        })
      }
      applicationCounts={new Map(rows.map((row) => [row.id, row.applications]))}
      renderProgress={(id) => (
        <OpeningProgress
          totals={rows.find((row) => row.id === id)}
          isPending={stats.isPending}
          onRetry={stats.refetch}
        />
      )}
    />
  );
}
