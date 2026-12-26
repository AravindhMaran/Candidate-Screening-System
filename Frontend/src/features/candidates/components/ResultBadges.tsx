import { Ban, Check, CircleCheck, Clock, Hourglass, Minus, X } from "lucide-react";

import { Badge } from "@/components/Badge";
import type { Candidate } from "@/features/candidates/types";

const quizLabels = {
  in_progress: { label: "In progress", color: "blue", icon: Hourglass },
  submitted: { label: "Finished", color: "grey", icon: CircleCheck },
  expired: { label: "Time ran out", color: "grey", icon: Clock },
  blocked: { label: "Blocked", color: "amber", icon: Ban },
} as const;

export function MatchBadge({ candidate }: { candidate: Candidate }) {
  return candidate.is_matched ? (
    <Badge color="green" icon={Check}>
      Matched
    </Badge>
  ) : (
    <Badge color="grey" icon={X}>
      Not matched
    </Badge>
  );
}

export function QuizBadge({ candidate }: { candidate: Candidate }) {
  if (candidate.quiz_status) {
    const { label, color, icon } = quizLabels[candidate.quiz_status];
    return (
      <Badge color={color} icon={icon}>
        {label}
      </Badge>
    );
  }
  return (
    <Badge color="grey" icon={candidate.can_take_quiz ? Clock : Minus}>
      {candidate.can_take_quiz ? "Not started" : "Not offered"}
    </Badge>
  );
}

/** Shows nothing until there is a score. */
export function PassBadge({ candidate }: { candidate: Candidate }) {
  if (candidate.score === null || !candidate.total_questions) return null;
  return candidate.has_passed ? (
    <Badge color="green" icon={Check}>
      Passed
    </Badge>
  ) : (
    <Badge color="grey" icon={X}>
      Not passed
    </Badge>
  );
}
