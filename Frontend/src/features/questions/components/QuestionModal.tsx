import { type FormEvent, useState } from "react";

import { Button } from "@/components/Button";
import { TextArea } from "@/components/Input";
import { Message } from "@/components/Message";
import { Modal, ModalActions } from "@/components/Modal";
import { useUpdateQuestion } from "@/features/questions/api/questions";
import type { Question } from "@/features/questions/types";

export function QuestionModal({ question, onClose }: { question: Question; onClose: () => void }) {
  const [text, setText] = useState(question.question_text);
  const [options, setOptions] = useState(question.options);
  const updateQuestion = useUpdateQuestion();

  const texts = options.map((option) => option.option_text.trim());
  const hasRepeats = new Set(texts).size < texts.length;

  function save(event: FormEvent) {
    event.preventDefault();
    if (hasRepeats) return;
    updateQuestion.mutate(
      { id: question.id, changes: { question_text: text, options } },
      { onSuccess: onClose },
    );
  }

  return (
    <Modal title="Edit question" onClose={onClose} wide>
      <form onSubmit={save} className="space-y-4">
        <TextArea
          label="Question"
          required
          maxLength={2000}
          rows={3}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <fieldset className="space-y-3">
          <legend className="mb-2 text-sm text-muted">
            Select the circle next to the correct answer.
          </legend>
          {options.map((option) => (
            <div key={option.label} className="flex items-end gap-3">
              <input
                type="radio"
                name="correct"
                aria-label={`Option ${option.label} is correct`}
                className="focus-ring tick mb-3.5 rounded-full max-md:mb-4"
                checked={option.is_correct}
                onChange={() =>
                  setOptions(
                    options.map((other) => ({
                      ...other,
                      is_correct: other.label === option.label,
                    })),
                  )
                }
              />
              <TextArea
                label={`Option ${option.label}`}
                className="min-w-0 flex-1"
                required
                maxLength={500}
                rows={1}
                value={option.option_text}
                onChange={(event) =>
                  setOptions(
                    options.map((other) =>
                      other.label === option.label
                        ? { ...other, option_text: event.target.value }
                        : other,
                    ),
                  )
                }
              />
            </div>
          ))}
        </fieldset>
        {hasRepeats && <Message kind="error">Two options are the same.</Message>}
        {updateQuestion.error && <Message kind="error">{updateQuestion.error.message}</Message>}
        <ModalActions>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={updateQuestion.isPending || hasRepeats}>
            Save
          </Button>
        </ModalActions>
      </form>
    </Modal>
  );
}
