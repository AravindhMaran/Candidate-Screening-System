import { Check } from "lucide-react";

import type { QuizQuestion } from "@/features/quiz/types";

interface QuestionNavProps {
  questions: QuizQuestion[];
  current: number;
  onSelect: (index: number) => void;
}

/** A numbered step for each question, with a tick once it is answered. */
export function QuestionNav({ questions, current, onSelect }: QuestionNavProps) {
  return (
    <nav
      aria-label="Questions"
      className="-m-1 grid max-h-44 grid-cols-[repeat(auto-fit,minmax(3rem,1fr))] gap-1.5 overflow-y-auto p-1"
    >
      {questions.map((question, index) => {
        const isAnswered = question.selected_option_id !== null;
        const isCurrent = index === current;
        return (
          <button
            key={question.id}
            type="button"
            aria-label={`Question ${index + 1}, ${isAnswered ? "answered" : "not answered"}`}
            aria-current={isCurrent ? "step" : undefined}
            onClick={() => onSelect(index)}
            className={`flex h-9 cursor-pointer items-center justify-center gap-1 rounded-md border text-sm font-semibold tabular-nums hover:bg-hover focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-link max-md:h-10 ${
              isAnswered ? "bg-pick text-link" : "bg-surface"
            } ${isCurrent ? "border-link shadow-[inset_0_0_0_1px_var(--color-link)]" : isAnswered ? "border-link/45" : "border-edge"}`}
          >
            {index + 1}
            {isAnswered && <Check aria-hidden="true" className="size-3.5" />}
          </button>
        );
      })}
    </nav>
  );
}
