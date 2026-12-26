import { useQuery } from "@tanstack/react-query";
import { CircleCheck } from "lucide-react";
import { useNavigate, useParams } from "react-router";

import { BackLink } from "@/components/BackLink";
import { ButtonLink } from "@/components/Button";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { applicationsQuery } from "@/features/applications/api/applications";
import { ApplyForm } from "@/features/applications/components/ApplyForm";
import { openingQuery } from "@/features/openings/api/openings";
import type { Opening } from "@/features/openings/types";

const backLink = <BackLink to="/openings">All openings</BackLink>;

export function OpeningPage() {
  const { openingId = "" } = useParams();
  const { data: opening, isPending, error, refetch } = useQuery(openingQuery(openingId));
  const applications = useQuery(applicationsQuery);
  const navigate = useNavigate();
  const application = applications.data?.find((item) => item.opening_id === opening?.id);

  if (!opening || error) {
    return (
      <Page title="Job opening" back={backLink}>
        <PageBody>
          {isPending && <Loading />}
          {error && <LoadError error={error} onRetry={refetch} />}
        </PageBody>
      </Page>
    );
  }
  return (
    <Page title={opening.title} back={backLink}>
      <div className="grid grid-cols-1 flex-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,30rem)] 2xl:grid-cols-[minmax(0,1fr)_36rem]">
        <OpeningText opening={opening} />
        <div className="gutter border-line bg-sunken py-6 max-lg:border-t lg:border-l lg:px-8">
          {applications.isPending && <Loading />}
          {applications.error && !applications.data && (
            <LoadError error={applications.error} onRetry={applications.refetch} />
          )}
          {application && (
            <section>
              <h2 className="section-title flex items-center gap-2">
                <CircleCheck aria-hidden="true" className="size-4.5 text-good" />
                You have applied for this opening.
              </h2>
              <p className="mt-1 mb-4 text-muted">You can apply for each opening once.</p>
              <ButtonLink to={`/applications/${application.id}`}>View application</ButtonLink>
            </section>
          )}
          {applications.data && !application && (
            <ApplyForm
              key={opening.id}
              openingId={opening.id}
              onApplied={({ id }) => navigate(`/applications/${id}`)}
            />
          )}
        </div>
      </div>
    </Page>
  );
}

function OpeningText({ opening }: { opening: Opening }) {
  return (
    <article className="gutter space-y-7 bg-surface py-6">
      <section>
        <h2 className="section-title mb-1.5">About the job</h2>
        <p className="max-w-[72ch] leading-relaxed break-words whitespace-pre-line">
          {opening.description}
        </p>
      </section>
      <SkillList
        title="Required skills"
        names={opening.skills.filter((s) => s.is_required).map((s) => s.name)}
      />
      <SkillList
        title="Good to have"
        names={opening.skills.filter((s) => !s.is_required).map((s) => s.name)}
      />
    </article>
  );
}

function SkillList({ title, names }: { title: string; names: string[] }) {
  if (names.length === 0) return null;
  return (
    <section>
      <h2 className="section-title">{title}</h2>
      <ul className="mt-1.5 max-w-[45rem] border-t border-line sm:columns-2 sm:gap-10">
        {names.map((name) => (
          <li key={name} className="break-inside-avoid border-b border-line py-2 break-words">
            {name}
          </li>
        ))}
      </ul>
    </section>
  );
}
