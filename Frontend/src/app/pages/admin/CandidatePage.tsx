import { useQuery } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router";

import { BackLink } from "@/components/BackLink";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Message } from "@/components/Message";
import { Page, PageBody } from "@/components/Page";
import { candidateQuery } from "@/features/candidates/api/candidates";
import { CandidateActions } from "@/features/candidates/components/CandidateActions";
import { CandidateResult } from "@/features/candidates/components/CandidateResult";
import { adminResumeFileUrl } from "@/features/resumes/api/resumes";
import { ResumeView } from "@/features/resumes/components/ResumeView";
import { formatDateTime } from "@/utils/formatDate";

/** The resume and the result side by side, so one can be checked against the other. */
export function CandidatePage() {
  const { applicationId = "" } = useParams();
  const navigate = useNavigate();
  const { data: candidate, isPending, error, refetch } = useQuery(candidateQuery(applicationId));

  if (!candidate) {
    return (
      <PageBody>
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
      </PageBody>
    );
  }
  const candidatesPage = `/admin/openings/${candidate.opening_id}/candidates`;
  return (
    <div className="flex flex-1 flex-col xl:pane-height xl:flex-none">
      <Page
        title={candidate.full_name}
        back={<BackLink to={candidatesPage}>Candidates for {candidate.opening_title}</BackLink>}
        note={`Signed in as ${candidate.email}. Applied ${formatDateTime(candidate.applied_at)}.`}
        actions={
          <CandidateActions candidate={candidate} onDeleted={() => navigate(candidatesPage)} />
        }
      >
        {!candidate.is_active && (
          <div className="gutter border-b border-line bg-surface py-3">
            <Message kind="warning">This application has been deleted.</Message>
          </div>
        )}
        <div className="grid grid-cols-1 min-h-0 flex-1 xl:grid-cols-[minmax(0,1fr)_minmax(0,46%)]">
          <div className="border-line bg-surface max-xl:border-b xl:order-last xl:overflow-y-auto xl:border-l">
            <CandidateResult candidate={candidate} />
          </div>
          <div className="gutter py-5 xl:overflow-y-auto">
            <ResumeView
              resume={candidate.resume}
              fileUrl={adminResumeFileUrl(candidate.resume.id)}
            />
          </div>
        </div>
      </Page>
    </div>
  );
}
