import { useQuery } from "@tanstack/react-query";
import { CircleCheck, FileText, Inbox, ListChecks } from "lucide-react";

import { Badge } from "@/components/Badge";
import { ButtonLink } from "@/components/Button";
import { Empty } from "@/components/Empty";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { Cell, Row, RowActions, Table } from "@/components/Table";
import { applicationsQuery } from "@/features/applications/api/applications";
import type { Application } from "@/features/applications/types";
import { formatDateTime } from "@/utils/formatDate";

export function ApplicationsPage() {
  const { data: applications, isPending, error, refetch } = useQuery(applicationsQuery);

  return (
    <Page title="My applications">
      <PageBody>
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
        {applications?.length === 0 && (
          <Empty icon={Inbox} action={<ButtonLink to="/openings">See job openings</ButtonLink>}>
            You have not applied for any openings yet.
          </Empty>
        )}
        {applications && applications.length > 0 && (
          <Table headings={["Job title", "Applied on", "Status", "Actions"]}>
            {applications.map((application) => (
              <ApplicationRow key={application.id} application={application} />
            ))}
          </Table>
        )}
      </PageBody>
    </Page>
  );
}

function ApplicationRow({ application }: { application: Application }) {
  const hasQuiz = application.next === "quiz";
  return (
    <Row>
      <Cell className="font-semibold md:w-[36%]">{application.opening_title}</Cell>
      <Cell label="Applied on">{formatDateTime(application.applied_at)}</Cell>
      <Cell label="Status">
        {hasQuiz ? (
          <Badge color="blue" icon={ListChecks}>
            Quiz available
          </Badge>
        ) : (
          <Badge color="grey" icon={CircleCheck}>
            Received
          </Badge>
        )}
      </Cell>
      <Cell>
        <RowActions>
          <ButtonLink variant="secondary" to={`/resumes/${application.resume_id}`}>
            <FileText aria-hidden="true" />
            View resume
          </ButtonLink>
          <ButtonLink
            variant={hasQuiz ? "primary" : "secondary"}
            className="min-w-18"
            to={`/applications/${application.id}`}
          >
            Open
          </ButtonLink>
        </RowActions>
      </Cell>
    </Row>
  );
}
