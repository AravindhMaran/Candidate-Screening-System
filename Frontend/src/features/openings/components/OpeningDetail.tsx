import { Circle, CircleCheck } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router";

import { Badge } from "@/components/Badge";
import { Properties, Property } from "@/components/Properties";
import { isReady, statusOf } from "@/features/openings/components/openingStatus";
import type { AdminOpening } from "@/features/openings/types";
import { countOf } from "@/utils/countOf";
import { formatDate } from "@/utils/formatDate";

interface OpeningDetailProps {
  opening: AdminOpening;
  actions: ReactNode;
  /** How far its candidates got. */
  progress: ReactNode;
}

export function OpeningDetail({ opening, actions, progress }: OpeningDetailProps) {
  const status = statusOf(opening);
  const names = (isRequired: boolean) =>
    opening.skills
      .filter((skill) => skill.is_required === isRequired)
      .map((skill) => skill.name)
      .join(", ") || "None";

  return (
    <article>
      <header className="flex flex-wrap items-start justify-between gap-x-5 gap-y-3 border-b border-line pb-5">
        <div className="min-w-0">
          <h2 className="page-title">{opening.title}</h2>
          <p className="mt-0.5 flex flex-wrap items-center gap-x-4 text-sm text-muted">
            <Badge color={status.color} icon={status.icon}>
              {status.label}
            </Badge>
            Created {formatDate(opening.created_at)}
          </p>
        </div>
        {actions}
      </header>
      <div className="grid grid-cols-1 gap-x-11 gap-y-8 pt-5 xl:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="space-y-8">
          {opening.is_active && opening.status === "draft" ? (
            <Checklist opening={opening} />
          ) : (
            opening.is_active && (
              <section>
                <h3 className="section-title">Candidates</h3>
                {progress}
              </section>
            )
          )}
          <section>
            <h3 className="section-title mb-1.5">Description</h3>
            <p className="max-w-[72ch] leading-relaxed break-words whitespace-pre-line">
              {opening.description}
            </p>
          </section>
        </div>
        <div className="space-y-8">
          <section>
            <h3 className="section-title">Skills</h3>
            <Properties>
              <Property name="Required">{names(true)}</Property>
              <Property name="Optional">{names(false)}</Property>
              <Property name="Minimum match">{opening.min_match_percent}%</Property>
            </Properties>
          </section>
          <section>
            <div className="flex items-baseline justify-between gap-4">
              <h3 className="section-title">Quiz</h3>
              {opening.is_active && opening.question_count > 0 && (
                <Link
                  to={`/admin/openings/${opening.id}/questions`}
                  className="focus-ring rounded-sm text-sm text-link hover:underline"
                >
                  View questions
                </Link>
              )}
            </div>
            <Properties>
              <Property name="Questions">{opening.question_count || "None"}</Property>
              <Property name="Time limit">{countOf(opening.time_limit_minutes, "minute")}</Property>
              <Property name="Pass mark">{opening.pass_percent}%</Property>
            </Properties>
          </section>
        </div>
      </div>
    </article>
  );
}

function Checklist({ opening }: { opening: AdminOpening }) {
  const { skills, question_count: questions } = opening;
  return (
    <section>
      <h3 className="section-title">Before you publish</h3>
      <ul>
        <Step isDone={skills.length > 0} title={skills.length > 0 ? "Skills chosen" : "Add skills"}>
          {skills.length > 0
            ? `${countOf(skills.length, "skill")}, ${skills.filter((s) => s.is_required).length} required`
            : "An opening needs at least one. Use Edit to add them."}
        </Step>
        <Step isDone={questions > 0} title={questions > 0 ? "Questions added" : "Add questions"}>
          {questions > 0
            ? countOf(questions, "question")
            : "An opening needs at least one. Import them from Excel."}
        </Step>
        <Step isDone={false} title={isReady(opening) ? "Publish" : "Then publish"}>
          Candidates cannot see this opening until it is published.
        </Step>
      </ul>
    </section>
  );
}

interface StepProps {
  isDone: boolean;
  title: string;
  children: ReactNode;
}

function Step({ isDone, title, children }: StepProps) {
  const Icon = isDone ? CircleCheck : Circle;
  return (
    <li className="flex gap-3 border-b border-line py-2.5">
      <Icon
        role="img"
        aria-label={isDone ? "Done" : "To do"}
        className={`mt-0.5 size-4.5 shrink-0 ${isDone ? "text-good" : "text-field"}`}
      />
      <div>
        <p className="font-semibold">{title}</p>
        <p className="text-sm text-muted">{children}</p>
      </div>
    </li>
  );
}
