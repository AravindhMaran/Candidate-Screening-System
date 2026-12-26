import { Check, X } from "lucide-react";
import type { ReactNode } from "react";

import { Badge } from "@/components/Badge";
import { AnswerList } from "@/features/candidates/components/AnswerList";
import { Meter } from "@/features/candidates/components/Meter";
import { MatchBadge, PassBadge, QuizBadge } from "@/features/candidates/components/ResultBadges";
import { scorePercent, scoreText } from "@/features/candidates/scoreText";
import type { CandidateDetails, QuizReviewData } from "@/features/candidates/types";
import { formatDateTime } from "@/utils/formatDate";

const ruleBreaks = {
  left_page: "Left the page",
  right_click: "Right-clicked",
  copy_paste: "Copied or pasted",
};

/** The skill match, the score and every answer, one under the other. */
export function CandidateResult({ candidate }: { candidate: CandidateDetails }) {
  return (
    <>
      <SkillMatch candidate={candidate} />
      <QuizResult candidate={candidate} />
      {candidate.quiz && candidate.quiz.answers.length > 0 && (
        <AnswerList answers={candidate.quiz.answers} />
      )}
    </>
  );
}

function SkillMatch({ candidate }: { candidate: CandidateDetails }) {
  const { skills } = candidate;
  return (
    <Section
      title={`Skill match, ${candidate.match_percent}%`}
      status={<MatchBadge candidate={candidate} />}
    >
      <Meter percent={candidate.match_percent} minimum={candidate.min_match_percent} />
      <p className="flex justify-between gap-4 text-sm text-muted">
        <span>
          {skills.filter((skill) => skill.is_found).length} of {skills.length} skills found
        </span>
        <span>Minimum {candidate.min_match_percent}%</span>
      </p>
      <ul className="mt-3 grid grid-cols-1 gap-x-8 sm:grid-cols-2">
        {skills.map((skill) => (
          <li
            key={skill.skill_name}
            className="flex justify-between gap-4 border-t border-line py-2"
          >
            <span className="min-w-0 break-words">
              {skill.skill_name}{" "}
              {!skill.is_required && <span className="text-sm text-muted">(optional)</span>}
            </span>
            {skill.is_found ? (
              <Badge color="green" icon={Check}>
                Found
              </Badge>
            ) : (
              <Badge color="red" icon={X}>
                Missing
              </Badge>
            )}
          </li>
        ))}
      </ul>
      {candidate.allowed_at && (
        <p className="mt-3 text-sm text-muted">
          {candidate.allowed_by ?? "An admin"} allowed the quiz on{" "}
          {formatDateTime(candidate.allowed_at)}.
        </p>
      )}
    </Section>
  );
}

function QuizResult({ candidate }: { candidate: CandidateDetails }) {
  const { quiz } = candidate;
  const percent = scorePercent(candidate);
  const score = scoreText(candidate);
  return (
    <Section
      title={score ? `Quiz score, ${score}` : "Quiz"}
      status={score ? <PassBadge candidate={candidate} /> : <QuizBadge candidate={candidate} />}
    >
      {percent !== null && (
        <>
          <Meter percent={percent} minimum={candidate.pass_percent} />
          <p className="flex justify-between gap-4 text-sm text-muted">
            <span>{quiz && answerCounts(quiz.answers)}</span>
            <span className="shrink-0">Pass mark {candidate.pass_percent}%</span>
          </p>
        </>
      )}
      {!quiz && (
        <p className="mt-1 text-sm text-muted">
          {candidate.can_take_quiz
            ? "This candidate can take the quiz, but has not started it."
            : "The quiz is only offered to candidates who match. You can still allow it."}
        </p>
      )}
      {quiz && (
        <dl className="mt-3 grid grid-cols-[auto_minmax(0,1fr)] gap-x-5 gap-y-1.5 text-sm sm:grid-cols-[auto_minmax(0,1fr)_auto_minmax(0,1fr)]">
          <dt className="text-muted">Status</dt>
          <dd>
            <QuizBadge candidate={candidate} />
          </dd>
          <dt className="text-muted">Rule breaks</dt>
          <dd>{quiz.rule_breaks.length || "None"}</dd>
          <dt className="text-muted">Started</dt>
          <dd>{formatDateTime(quiz.started_at)}</dd>
          <dt className="text-muted">Ended</dt>
          <dd>{quiz.ended_at ? formatDateTime(quiz.ended_at) : "Not yet"}</dd>
        </dl>
      )}
      {quiz && quiz.rule_breaks.length > 0 && (
        <ul className="mt-3 text-sm">
          {quiz.rule_breaks.map((ruleBreak) => (
            <li
              key={ruleBreak.created_at + ruleBreak.event_type}
              className="flex justify-between gap-4 border-t border-line py-2"
            >
              <span className="font-medium text-warn">{ruleBreaks[ruleBreak.event_type]}</span>
              <span className="text-muted">{formatDateTime(ruleBreak.created_at)}</span>
            </li>
          ))}
        </ul>
      )}
    </Section>
  );
}

function answerCounts(answers: QuizReviewData["answers"]): string {
  const chosen = answers.map(({ options }) => options.find((option) => option.is_selected));
  const correct = chosen.filter((option) => option?.is_correct).length;
  const empty = chosen.filter((option) => !option).length;
  return `${correct} correct, ${answers.length - correct - empty} wrong, ${empty} not answered`;
}

interface SectionProps {
  title: string;
  status: ReactNode;
  children: ReactNode;
}

function Section({ title, status, children }: SectionProps) {
  return (
    <section className="gutter border-b border-line py-4.5">
      <div className="flex items-center justify-between gap-4">
        <h2 className="section-title">{title}</h2>
        {status}
      </div>
      {children}
    </section>
  );
}
