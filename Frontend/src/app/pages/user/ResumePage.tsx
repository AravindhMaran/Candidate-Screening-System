import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router";

import { BackLink } from "@/components/BackLink";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page } from "@/components/Page";
import { resumeFileUrl, resumeQuery } from "@/features/resumes/api/resumes";
import { ResumeView } from "@/features/resumes/components/ResumeView";

export function ResumePage() {
  const { resumeId = "" } = useParams();
  const { data: resume, isPending, error, refetch } = useQuery(resumeQuery(resumeId));

  return (
    <Page
      title="What we read from your resume"
      back={<BackLink to="/applications">My applications</BackLink>}
    >
      <div className="gutter flex-1 py-5">
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
        {resume && !error && <ResumeView resume={resume} fileUrl={resumeFileUrl(resume.id)} />}
      </div>
    </Page>
  );
}
