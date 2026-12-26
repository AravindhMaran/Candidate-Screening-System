import { useQuery } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router";

import { BackLink } from "@/components/BackLink";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { adminOpeningQuery } from "@/features/openings/api/adminOpenings";
import { OpeningForm } from "@/features/openings/components/OpeningForm";
import { skillsQuery } from "@/features/skills/api/skills";

/** Creates an opening at /admin/openings/new, and edits one at /admin/openings/{id}. */
export function EditOpeningPage() {
  const { openingId } = useParams();
  const navigate = useNavigate();
  const skills = useQuery(skillsQuery);
  const opening = useQuery({
    ...adminOpeningQuery(openingId ?? ""),
    enabled: openingId !== undefined,
  });

  const failed = [skills, opening].find((query) => query.error && !query.data);
  const isReady = skills.data && (openingId === undefined || opening.data);
  const listState = openingId ? { openingId: Number(openingId) } : null;

  return (
    <Page
      title={openingId ? "Edit opening" : "New opening"}
      back={
        <BackLink to="/admin/openings" state={listState}>
          {opening.data?.title ?? "All openings"}
        </BackLink>
      }
    >
      {failed?.error && (
        <PageBody>
          <LoadError error={failed.error} onRetry={failed.refetch} />
        </PageBody>
      )}
      {!failed && !isReady && (
        <PageBody>
          <Loading />
        </PageBody>
      )}
      {!failed && isReady && (
        <OpeningForm
          key={openingId}
          opening={opening.data}
          skillOptions={skills.data.filter((skill) => skill.is_active)}
          onSaved={(id) =>
            navigate("/admin/openings", { state: id === undefined ? null : { openingId: id } })
          }
        />
      )}
    </Page>
  );
}
