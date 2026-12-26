import { ArrowLeft, ArrowRight } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/Button";
import { Message } from "@/components/Message";
import { Modal, ModalActions } from "@/components/Modal";
import { useReportRuleBreak, useSaveAnswer, useSubmitQuiz } from "@/features/quiz/api/quiz";
import { Countdown } from "@/features/quiz/components/Countdown";
import { QuestionNav } from "@/features/quiz/components/QuestionNav";
import { QuestionOptions } from "@/features/quiz/components/QuestionOptions";
import { useRuleWatch } from "@/features/quiz/hooks/useRuleWatch";
import type { Quiz } from "@/features/quiz/types";
import { countOf } from "@/utils/countOf";

interface QuizRunnerProps {
  applicationId: string;
  quiz: Quiz;
  /** When the quiz was loaded, by this computer's clock. */
  loadedAt: number;
  onTimeUp: () => void;
}

export function QuizRunner({ applicationId, quiz, loadedAt, onTimeUp }: QuizRunnerProps) {
  const [index, setIndex] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showWarning, setShowWarning] = useState(false);
  const saveAnswer = useSaveAnswer(applicationId);
  const submitQuiz = useSubmitQuiz(applicationId);
  const reportRuleBreak = useReportRuleBreak(applicationId);

  useRuleWatch((type) =>
    reportRuleBreak.mutate(type, {
      onSuccess: ({ result }) => {
        if (result === "warning") setShowWarning(true);
      },
    }),
  );

  const question = quiz.questions[index];
  if (!question) return null;
  const total = quiz.questions.length;
  const unanswered = quiz.questions.filter((item) => item.selected_option_id === null).length;
  const hasUsedWarning =
    quiz.warning_used || reportRuleBreak.data?.result === "warning" || showWarning;

  return (
    <div className="flex flex-1 flex-col select-none">
      <div className="sticky top-0 z-10 border-b border-line bg-bar">
        <div className="mx-auto flex max-w-[50rem] items-center justify-between gap-4 px-4 py-2.5 sm:px-6">
          <p className="min-w-0 font-semibold break-words">{quiz.opening_title}</p>
          <Countdown endsAt={loadedAt + (quiz.seconds_left ?? 0) * 1000} onEnd={onTimeUp} />
        </div>
      </div>

      <div className="mx-auto w-full max-w-[50rem] flex-1 space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        <div>
          <QuestionNav questions={quiz.questions} current={index} onSelect={setIndex} />
          <div className="mt-3 flex justify-between gap-4 text-sm text-muted">
            <h1>
              Question {index + 1} of {total}
            </h1>
            <p>
              {total - unanswered} of {total} answered
            </p>
          </div>
        </div>
        {hasUsedWarning && (
          <Message kind="warning">
            You have used your only warning. Breaking a test rule again ends your quiz.
          </Message>
        )}
        <QuestionOptions
          key={question.id}
          question={question}
          number={index + 1}
          onChoose={(optionId) => saveAnswer.mutate({ questionId: question.id, optionId })}
        />
        {saveAnswer.error && (
          <Message kind="error">
            Your last answer was not saved. Please choose it again. ({saveAnswer.error.message})
          </Message>
        )}
        {reportRuleBreak.error && <Message kind="error">{reportRuleBreak.error.message}</Message>}
      </div>

      <div className="sticky bottom-0 border-t border-line bg-bar">
        <div className="mx-auto flex max-w-[50rem] justify-between gap-2 px-4 py-3 sm:px-6">
          <Button variant="secondary" disabled={index === 0} onClick={() => setIndex(index - 1)}>
            <ArrowLeft aria-hidden="true" />
            Previous
          </Button>
          {index < total - 1 ? (
            <Button onClick={() => setIndex(index + 1)}>
              Next
              <ArrowRight aria-hidden="true" />
            </Button>
          ) : (
            <Button onClick={() => setIsSubmitting(true)}>Submit quiz</Button>
          )}
        </div>
      </div>

      {isSubmitting && !showWarning && (
        <Modal title="Submit your quiz?" onClose={() => setIsSubmitting(false)}>
          <p>
            {unanswered > 0
              ? `You have not answered ${countOf(unanswered, "question")}. `
              : "You have answered every question. "}
            You cannot change your answers after this.
          </p>
          {submitQuiz.error && (
            <div className="mt-4">
              <Message kind="error">{submitQuiz.error.message}</Message>
            </div>
          )}
          <ModalActions>
            <Button variant="secondary" onClick={() => setIsSubmitting(false)}>
              Go back
            </Button>
            <Button disabled={submitQuiz.isPending} onClick={() => submitQuiz.mutate()}>
              Submit
            </Button>
          </ModalActions>
        </Modal>
      )}
      {showWarning && (
        <Modal title="This is your only warning" onClose={() => setShowWarning(false)}>
          <p>
            You left the page, right-clicked, copied or pasted, which breaks the test rules. If it
            happens again, your quiz will end immediately. The time is still running.
          </p>
          <ModalActions>
            <Button onClick={() => setShowWarning(false)}>Continue the quiz</Button>
          </ModalActions>
        </Modal>
      )}
    </div>
  );
}
