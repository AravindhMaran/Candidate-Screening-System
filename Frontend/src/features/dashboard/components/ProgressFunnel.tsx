import { Funnel } from "@/components/Funnel";
import type { Totals } from "@/features/dashboard/types";

/** How far candidates get. Each bar is a share of all applications. */
export function ProgressFunnel({ totals }: { totals: Totals }) {
  const { applications, matched, finished, passed, blocked } = totals;
  return (
    <Funnel
      total={applications}
      steps={[
        { label: "Applied", value: applications },
        { label: "Matched", value: matched },
        {
          label: "Quiz ended",
          value: finished,
          note: blocked > 0 ? `${blocked} blocked for breaking the test rules` : undefined,
        },
        { label: "Passed", value: passed },
      ]}
    />
  );
}
