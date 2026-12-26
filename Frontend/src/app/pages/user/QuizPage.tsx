import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router";

import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { quizQuery } from "@/features/quiz/api/quiz";
import { QuizEnded } from "@/features/quiz/components/QuizEnded";
import { QuizIntro } from "@/features/quiz/components/QuizIntro";
import { QuizRunner } from "@/features/quiz/components/QuizRunner";

export function QuizPage() {
  const { applicationId = "" } = useParams();
  const {
    data: quiz,
    dataUpdatedAt,
    isPending,
    error,
    refetch,
  } = useQuery(quizQuery(applicationId));

  if (!quiz) {
    return (
      <div className="gutter py-6">
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
      </div>
    );
  }
  if (quiz.status === "not_started") {
    return <QuizIntro applicationId={applicationId} quiz={quiz} />;
  }
  if (quiz.status !== "in_progress") return <QuizEnded status={quiz.status} />;
  return (
    <>
      {error && (
        <div className="gutter py-3">
          <LoadError error={error} onRetry={refetch} />
        </div>
      )}
      <QuizRunner
        applicationId={applicationId}
        quiz={quiz}
        loadedAt={dataUpdatedAt}
        // The backend ends the quiz, so ask it. If its clock has a moment left, the timer goes on.
        onTimeUp={refetch}
      />
    </>
  );
}
