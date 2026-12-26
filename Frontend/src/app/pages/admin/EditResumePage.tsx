import { useQuery } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router";

import { BackLink } from "@/components/BackLink";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { candidateQuery } from "@/features/candidates/api/candidates";
import { ResumeForm } from "@/features/resumes/components/ResumeForm";

export function EditResumePage() {
  const { applicationId = "" } = useParams();
  const navigate = useNavigate();
  const { data: candidate, isPending, error, refetch } = useQuery(candidateQuery(applicationId));
  const candidatePage = `/admin/applications/${applicationId}`;

  return (
    <Page
      title="Correct details"
      back={<BackLink to={candidatePage}>{candidate?.full_name ?? "Candidate"}</BackLink>}
      note="This changes what we read from the resume, not the PDF or the match result. The candidate can see these details."
    >
      {candidate ? (
        <ResumeForm
          resume={candidate.resume}
          cancelTo={candidatePage}
          onSaved={() => navigate(candidatePage)}
        />
      ) : (
        <PageBody>
          {isPending && <Loading />}
          {error && <LoadError error={error} onRetry={refetch} />}
        </PageBody>
      )}
    </Page>
  );
}
