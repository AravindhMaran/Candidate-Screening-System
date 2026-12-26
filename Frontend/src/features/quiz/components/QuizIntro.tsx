import { Button } from "@/components/Button";
import { Message } from "@/components/Message";
import { CenterPanel } from "@/components/Page";
import { useStartQuiz } from "@/features/quiz/api/quiz";
import type { Quiz } from "@/features/quiz/types";
import { countOf } from "@/utils/countOf";

export function QuizIntro({ applicationId, quiz }: { applicationId: string; quiz: Quiz }) {
  const startQuiz = useStartQuiz(applicationId);

  return (
    <CenterPanel>
      <p className="text-sm text-muted">{quiz.opening_title}</p>
      <h1 className="page-title">Before you start</h1>
      <ul className="mt-4 mb-6 list-outside list-disc space-y-2 pl-5 marker:text-muted">
        <li>
          There {quiz.question_count === 1 ? "is" : "are"}{" "}
          {countOf(quiz.question_count, "question")}, and you have{" "}
          <strong>{countOf(quiz.time_limit_minutes ?? 0, "minute")}</strong>.
        </li>
        <li>
          The time starts when you press the button and does not stop, even if you close the page.
        </li>
        <li>
          Each answer is saved as you choose it. You can change your answers until you submit.
        </li>
        <li>You can take this quiz only once.</li>
      </ul>
      <Message kind="warning">
        <p className="font-semibold">Test rules</p>
        <p className="mt-0.5">
          Do not leave this page, switch to another tab or window, right-click, copy or paste. You
          get <strong>one warning</strong>. The second time, your quiz ends immediately.
        </p>
      </Message>
      {startQuiz.error && (
        <div className="mt-4">
          <Message kind="error">{startQuiz.error.message}</Message>
        </div>
      )}
      <Button
        className="mt-6 w-full"
        disabled={startQuiz.isPending || startQuiz.isSuccess}
        onClick={() => startQuiz.mutate()}
      >
        Start quiz
      </Button>
    </CenterPanel>
  );
}
