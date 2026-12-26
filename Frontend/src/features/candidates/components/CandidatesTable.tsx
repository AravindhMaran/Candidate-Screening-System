import { ChevronRight, Trash2 } from "lucide-react";
import { Link } from "react-router";

import { Badge } from "@/components/Badge";
import { Cell, Row, Table } from "@/components/Table";
import { MatchBadge, PassBadge, QuizBadge } from "@/features/candidates/components/ResultBadges";
import { scoreText } from "@/features/candidates/scoreText";
import type { Candidate } from "@/features/candidates/types";
import { formatDateTime } from "@/utils/formatDate";

export function CandidatesTable({ candidates }: { candidates: Candidate[] }) {
  return (
    <Table headings={["Candidate", "Applied on", "Skill match", "Quiz", "Score", "Actions"]}>
      {candidates.map((candidate) => (
        <Row key={candidate.id}>
          <Cell className="md:w-[30%]">
            <div className="flex flex-wrap items-center gap-x-3">
              <Link
                to={`/admin/applications/${candidate.id}`}
                // The link covers the whole row.
                className="font-semibold after:absolute after:inset-0 hover:text-link focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:outline-link"
              >
                {candidate.full_name}
              </Link>
              {!candidate.is_active && (
                <Badge color="grey" icon={Trash2}>
                  Deleted
                </Badge>
              )}
            </div>
            <p className="text-sm text-muted">{candidate.email}</p>
          </Cell>
          <Cell label="Applied on">{formatDateTime(candidate.applied_at)}</Cell>
          <Cell label="Skill match">
            <span className="flex flex-wrap items-center gap-x-3">
              <span className="tabular-nums">{candidate.match_percent}%</span>
              <MatchBadge candidate={candidate} />
            </span>
          </Cell>
          <Cell label="Quiz">
            <QuizBadge candidate={candidate} />
          </Cell>
          <Cell label="Score">
            <span className="flex flex-wrap items-center gap-x-3">
              <span className="tabular-nums">{scoreText(candidate) ?? "–"}</span>
              <PassBadge candidate={candidate} />
            </span>
          </Cell>
          <Cell className="max-md:hidden md:w-8">
            <ChevronRight aria-hidden="true" className="size-4 text-muted" />
          </Cell>
        </Row>
      ))}
    </Table>
  );
}
