import { Pencil, RotateCcw, Trash2 } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import { DeleteModal } from "@/components/DeleteModal";
import { Menu } from "@/components/Menu";
import { Message } from "@/components/Message";
import { useDeleteQuestion, useUpdateQuestion } from "@/features/questions/api/questions";
import { QuestionCard } from "@/features/questions/components/QuestionCard";
import { QuestionModal } from "@/features/questions/components/QuestionModal";
import type { Question } from "@/features/questions/types";

export function QuestionList({ questions, locked }: { questions: Question[]; locked: boolean }) {
  const [questionToEdit, setQuestionToEdit] = useState<Question | null>(null);
  const [questionToDelete, setQuestionToDelete] = useState<Question | null>(null);
  const restoreQuestion = useUpdateQuestion();
  const deleteQuestion = useDeleteQuestion();
  const deleteForever = useDeleteQuestion();
  const isSaving = restoreQuestion.isPending || deleteQuestion.isPending || deleteForever.isPending;
  const error = restoreQuestion.error ?? deleteQuestion.error;

  /** Clears any error left by an earlier action, then runs this one. */
  const fresh = (run: () => void) => () => {
    restoreQuestion.reset();
    deleteQuestion.reset();
    deleteForever.reset();
    run();
  };

  function actions(question: Question, number: number) {
    const { id } = question;
    return (
      <>
        {question.is_active ? (
          <Button
            variant="secondary"
            disabled={isSaving}
            onClick={fresh(() => setQuestionToEdit(question))}
          >
            <Pencil aria-hidden="true" />
            Edit
          </Button>
        ) : (
          <Button
            variant="secondary"
            disabled={isSaving}
            onClick={fresh(() => restoreQuestion.mutate({ id, changes: { is_active: true } }))}
          >
            <RotateCcw aria-hidden="true" />
            Restore
          </Button>
        )}
        <Menu
          label={`More actions for question ${number}`}
          disabled={isSaving}
          items={[
            {
              label: question.is_active ? "Delete" : "Delete permanently",
              icon: Trash2,
              danger: true,
              onSelect: fresh(() =>
                question.is_active
                  ? deleteQuestion.mutate({ id, permanent: false })
                  : setQuestionToDelete(question),
              ),
            },
          ]}
        />
      </>
    );
  }

  return (
    <div className="space-y-4">
      {error && <Message kind="error">{error.message}</Message>}
      <ul>
        {questions.map((question, index) => (
          <QuestionCard
            key={question.id}
            number={String(index + 1)}
            text={question.question_text}
            options={question.options}
          >
            {!question.is_active && (
              <span className="mr-2">
                <Badge color="grey" icon={Trash2}>
                  Deleted
                </Badge>
              </span>
            )}
            {!locked && actions(question, index + 1)}
          </QuestionCard>
        ))}
      </ul>

      {questionToEdit && (
        <QuestionModal question={questionToEdit} onClose={() => setQuestionToEdit(null)} />
      )}
      {questionToDelete && (
        <DeleteModal
          title="Delete this question permanently?"
          error={deleteForever.error}
          isDeleting={deleteForever.isPending}
          onConfirm={() =>
            deleteForever.mutate(
              { id: questionToDelete.id, permanent: true },
              { onSuccess: () => setQuestionToDelete(null) },
            )
          }
          onClose={() => setQuestionToDelete(null)}
        >
          This removes the question and its four options. It cannot be undone.
        </DeleteModal>
      )}
    </div>
  );
}
