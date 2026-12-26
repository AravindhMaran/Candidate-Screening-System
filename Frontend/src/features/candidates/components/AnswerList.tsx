import { Check, Minus, X } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/Badge";
import { Checkbox } from "@/components/Checkbox";
import type { QuizReviewData } from "@/features/candidates/types";

type Answer = QuizReviewData["answers"][number];

/** Every option as it was shown, or only the chosen one followed by the correct one. */
function optionsToShow({ options }: Answer, showAll: boolean) {
  if (showAll) return options;
  return [
    ...options.filter((option) => option.is_selected),
    ...options.filter((option) => option.is_correct && !option.is_selected),
  ];
}

/** Every question in the order the candidate saw it. */
export function AnswerList({ answers }: { answers: Answer[] }) {
  const [showAll, setShowAll] = useState(false);
  return (
    <section className="gutter py-4.5">
      <div className="flex items-center justify-between gap-4 pb-2.5">
        <h2 className="section-title">Answers</h2>
        <Checkbox checked={showAll} onChange={(event) => setShowAll(event.target.checked)}>
          Show every option
        </Checkbox>
      </div>
      <ol>
        {answers.map((answer, index) => (
          <li
            key={index}
            className="grid grid-cols-[1.5rem_minmax(0,1fr)_auto] gap-x-2 border-t border-line py-3"
          >
            <span className="text-muted tabular-nums">{index + 1}</span>
            <p className="font-semibold break-words whitespace-pre-wrap">{answer.question_text}</p>
            <div>
              <ResultBadge answer={answer} />
            </div>
            <ul className="col-span-2 col-start-2 mt-1 space-y-0.5 text-sm">
              {optionsToShow(answer, showAll).map((option, number) => (
                <Option key={number} option={option} />
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </section>
  );
}

function ResultBadge({ answer }: { answer: Answer }) {
  const selected = answer.options.find((option) => option.is_selected);
  if (!selected) {
    return (
      <Badge color="grey" icon={Minus}>
        Not answered
      </Badge>
    );
  }
  return selected.is_correct ? (
    <Badge color="green" icon={Check}>
      Correct
    </Badge>
  ) : (
    <Badge color="red" icon={X}>
      Wrong
    </Badge>
  );
}

function Option({ option }: { option: Answer["options"][number] }) {
  const { is_selected: isSelected, is_correct: isCorrect } = option;
  const label = isSelected ? "Their answer" : isCorrect ? "Correct answer" : "";
  return (
    <li className="flex gap-3">
      <span className="w-24 shrink-0 text-muted">{label}</span>
      <span
        className={`min-w-0 break-words whitespace-pre-wrap ${isSelected || isCorrect ? "font-medium" : "text-muted"}`}
      >
        {option.option_text}
      </span>
    </li>
  );
}
