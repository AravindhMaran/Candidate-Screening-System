import { Check } from "lucide-react";
import type { ReactNode } from "react";

import { Badge } from "@/components/Badge";
import type { QuestionOption } from "@/features/questions/types";

interface QuestionCardProps {
  /** Such as "1" or "Row 2". */
  number: string;
  text: string;
  options: QuestionOption[];
  children?: ReactNode;
}

/** One question with its correct answer marked. Only for admins. */
export function QuestionCard({ number, text, options, children }: QuestionCardProps) {
  return (
    <li className="@container border-b border-line py-4 first:pt-0">
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <p className="min-w-0 flex-1 basis-40 py-1 font-semibold break-words whitespace-pre-wrap">
          <span className="mr-2 font-normal text-muted tabular-nums">{number}.</span>
          {text}
        </p>
        {children && <div className="flex items-center gap-1">{children}</div>}
      </div>
      <ul className="mt-2 grid grid-cols-1 gap-x-8 text-sm @xl:grid-cols-2">
        {options.map((option) => (
          <li key={option.label} className="flex gap-2.5 py-1">
            <span
              className={`w-4 shrink-0 font-semibold ${option.is_correct ? "text-good" : "text-muted"}`}
            >
              {option.label}
            </span>
            <span
              className={`min-w-0 break-words whitespace-pre-wrap ${option.is_correct ? "font-semibold" : ""}`}
            >
              {option.option_text}
            </span>
            {option.is_correct && (
              <Badge color="green" icon={Check}>
                Correct
              </Badge>
            )}
          </li>
        ))}
      </ul>
    </li>
  );
}
