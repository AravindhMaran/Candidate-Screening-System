import { useQuery } from "@tanstack/react-query";
import { Briefcase, ChevronRight, CircleDot, CircleSlash, PencilLine, Plus } from "lucide-react";
import { Link } from "react-router";

import { Badge } from "@/components/Badge";
import { ButtonLink } from "@/components/Button";
import { Empty } from "@/components/Empty";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { Properties, Property } from "@/components/Properties";
import { Cell, Row, Table } from "@/components/Table";
import { statsQuery } from "@/features/dashboard/api/stats";
import { ProgressFunnel } from "@/features/dashboard/components/ProgressFunnel";
import type { Stats } from "@/features/dashboard/types";

const statuses = {
  draft: { label: "Draft", color: "amber", icon: PencilLine },
  open: { label: "Open", color: "green", icon: CircleDot },
  closed: { label: "Closed", color: "grey", icon: CircleSlash },
} as const;

export function DashboardPage() {
  const { data: stats, isPending, error, refetch } = useQuery(statsQuery);

  return (
    <Page title="Dashboard">
      <PageBody>
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
        {stats?.openings.length === 0 && (
          <Empty
            icon={Briefcase}
            action={
              <ButtonLink to="/admin/openings/new">
                <Plus aria-hidden="true" />
                New opening
              </ButtonLink>
            }
          >
            No openings yet. Numbers appear here once candidates start to apply.
          </Empty>
        )}
        {stats && stats.openings.length > 0 && <Overview stats={stats} />}
      </PageBody>
    </Page>
  );
}

function Overview({ stats }: { stats: Stats }) {
  const count = (status: string) => stats.openings.filter((o) => o.status === status).length;
  return (
    <>
      <div className="grid grid-cols-1 gap-x-11 gap-y-7 pb-4 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <section>
          <h2 className="section-title">All candidates</h2>
          <ProgressFunnel totals={stats} />
        </section>
        <section>
          <h2 className="section-title">Openings</h2>
          <Properties>
            <Property name="Open openings">{stats.open_openings}</Property>
            <Property name="Drafts">{count("draft")}</Property>
            <Property name="Closed">{count("closed")}</Property>
          </Properties>
        </section>
      </div>
      <section>
        <h2 className="section-title mb-3">By opening</h2>
        <Table
          headings={[
            "Job title",
            "Status",
            "Applied",
            "Matched",
            "Quiz ended",
            "Passed",
            "Blocked",
            "Actions",
          ]}
        >
          {stats.openings.map((opening) => {
            const status = statuses[opening.status];
            return (
              <Row key={opening.id}>
                <Cell className="font-semibold md:w-[36%]">
                  <Link
                    to={`/admin/openings/${opening.id}/candidates`}
                    aria-label={`Candidates for ${opening.title}`}
                    // The link covers the whole row.
                    className="after:absolute after:inset-0 hover:text-link focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:outline-link"
                  >
                    {opening.title}
                  </Link>
                </Cell>
                <Cell label="Status">
                  <Badge color={status.color} icon={status.icon}>
                    {status.label}
                  </Badge>
                </Cell>
                <Cell label="Applied">{opening.applications}</Cell>
                <Cell label="Matched">{opening.matched}</Cell>
                <Cell label="Quiz ended">{opening.finished}</Cell>
                <Cell label="Passed">{opening.passed}</Cell>
                <Cell label="Blocked">{opening.blocked}</Cell>
                <Cell className="max-md:hidden md:w-8">
                  <ChevronRight aria-hidden="true" className="size-4 text-muted" />
                </Cell>
              </Row>
            );
          })}
        </Table>
      </section>
    </>
  );
}
