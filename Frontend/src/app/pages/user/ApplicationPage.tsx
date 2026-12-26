import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router";

import { BackLink } from "@/components/BackLink";
import { ButtonLink } from "@/components/Button";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { CenterPanel } from "@/components/Page";
import { Properties, Property } from "@/components/Properties";
import { applicationQuery } from "@/features/applications/api/applications";
import type { Application } from "@/features/applications/types";
import { formatDateTime } from "@/utils/formatDate";

export function ApplicationPage() {
  const { applicationId = "" } = useParams();
  const {
    data: application,
    isPending,
    error,
    refetch,
  } = useQuery(applicationQuery(applicationId));

  return (
    <CenterPanel>
      <div className="mb-4">
        <BackLink to="/applications">My applications</BackLink>
      </div>
      {isPending && <Loading />}
      {error && <LoadError error={error} onRetry={refetch} />}
      {application && !error && <NextStep application={application} />}
    </CenterPanel>
  );
}

function NextStep({ application }: { application: Application }) {
  const hasQuiz = application.next === "quiz";
  return (
    <>
      <h1 className="page-title">
        {hasQuiz ? "Your quiz is available" : "Your response has been received"}
      </h1>
      <p className="mt-1 text-muted">
        {hasQuiz ? "The next step for this opening is a short quiz." : "Thank you for applying."}
      </p>
      <div className="my-5 border-t border-line">
        <Properties>
          <Property name="Opening">{application.opening_title}</Property>
          <Property name="Applied on">{formatDateTime(application.applied_at)}</Property>
        </Properties>
      </div>
      <div className="flex flex-wrap gap-2">
        {hasQuiz && (
          <ButtonLink to={`/applications/${application.id}/quiz`}>Go to the quiz</ButtonLink>
        )}
        <ButtonLink variant="secondary" to={`/resumes/${application.resume_id}`}>
          View what we read from your resume
        </ButtonLink>
      </div>
    </>
  );
}
