import { Check } from "lucide-react";

import type { QuizQuestion } from "@/features/quiz/types";

interface QuestionOptionsProps {
  question: QuizQuestion;
  number: number;
  onChoose: (optionId: number) => void;
}

/** One question and its four options. */
export function QuestionOptions({ question, number, onChoose }: QuestionOptionsProps) {
  return (
    <fieldset className="min-w-0">
      <legend className="sr-only">Question {number}</legend>
      <p
        id="question-text"
        className="mb-6 text-[1.375rem] leading-snug font-semibold tracking-tight break-words whitespace-pre-wrap max-sm:text-[1.1875rem]"
      >
        {question.question_text}
      </p>
      <div role="radiogroup" aria-labelledby="question-text" className="space-y-2.5">
        {question.options.map((option, position) => (
          <label
            key={option.id}
            className="group flex min-h-14 cursor-pointer items-center gap-4 rounded-lg border border-edge bg-surface px-4 py-3 text-[1rem] hover:border-field hover:bg-hover has-checked:border-link has-checked:bg-pick has-checked:shadow-[inset_0_0_0_1px_var(--color-link)] has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-link"
          >
            <input
              type="radio"
              name={`question-${question.id}`}
              className="sr-only"
              checked={question.selected_option_id === option.id}
              onChange={() => onChoose(option.id)}
            />
            {/* The letter is only a picture here, so it is not read out with the answer. */}
            <span
              aria-hidden="true"
              data-letter={"ABCD"[position]}
              className="w-3.5 shrink-0 font-bold text-muted group-has-checked:text-link before:content-[attr(data-letter)]"
            />
            <span className="min-w-0 flex-1 break-words whitespace-pre-wrap group-has-checked:font-semibold">
              {option.option_text}
            </span>
            <Check
              aria-hidden="true"
              className="invisible size-4.5 shrink-0 text-link group-has-checked:visible"
            />
          </label>
        ))}
      </div>
    </fieldset>
  );
}
