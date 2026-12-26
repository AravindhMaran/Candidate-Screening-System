import { useQuery } from "@tanstack/react-query";
import { ListChecks } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";

import { BackLink } from "@/components/BackLink";
import { Empty } from "@/components/Empty";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Message } from "@/components/Message";
import { Page, PageBody } from "@/components/Page";
import { ShowDeleted } from "@/components/ShowDeleted";
import { adminOpeningQuery } from "@/features/openings/api/adminOpenings";
import { questionsQuery } from "@/features/questions/api/questions";
import { ImportQuestions } from "@/features/questions/components/ImportQuestions";
import { QuestionList } from "@/features/questions/components/QuestionList";
import { countOf } from "@/utils/countOf";

export function QuestionsPage() {
  const { openingId = "" } = useParams();
  const [showDeleted, setShowDeleted] = useState(false);
  const opening = useQuery(adminOpeningQuery(openingId));
  const questions = useQuery({
    ...questionsQuery(opening.data?.id ?? 0),
    enabled: opening.data !== undefined,
  });

  const failed = [opening, questions].find((query) => query.error && !query.data);
  const active = questions.data?.filter((question) => question.is_active) ?? [];
  const visible = showDeleted ? (questions.data ?? []) : active;
  const isLocked = opening.data?.questions_locked ?? false;

  return (
    <Page
      title={opening.data ? `Questions for ${opening.data.title}` : "Questions"}
      back={
        <BackLink to="/admin/openings" state={{ openingId: Number(openingId) }}>
          All openings
        </BackLink>
      }
    >
      {failed?.error && (
        <PageBody>
          <LoadError error={failed.error} onRetry={failed.refetch} />
        </PageBody>
      )}
      {!failed && !(opening.data && questions.data) && (
        <PageBody>
          <Loading />
        </PageBody>
      )}
      {!failed && opening.data && questions.data && (
        <div
          className={`grid grid-cols-1 flex-1 ${isLocked ? "" : "lg:grid-cols-[26rem_minmax(0,1fr)]"}`}
        >
          {!isLocked && (
            <div className="border-line bg-sunken max-lg:border-b lg:border-r">
              <ImportQuestions openingId={opening.data.id} existingCount={active.length} />
            </div>
          )}
          <PageBody>
            {isLocked && (
              <Message kind="warning">
                Someone has already started this quiz, so its questions cannot be changed.
              </Message>
            )}
            <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
              <h2 className="section-title">{countOf(active.length, "question")}</h2>
              <ShowDeleted checked={showDeleted} onChange={setShowDeleted} />
            </div>
            {visible.length > 0 ? (
              <QuestionList questions={visible} locked={isLocked} />
            ) : (
              <Empty icon={ListChecks}>
                No questions to show. Import them from an Excel file. An opening needs at least one
                before it can be published.
              </Empty>
            )}
          </PageBody>
        </div>
      )}
    </Page>
  );
}
