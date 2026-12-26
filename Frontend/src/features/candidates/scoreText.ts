import type { Candidate } from "@/features/candidates/types";

/** Rounded down, so 59.9% never looks like a pass at 60%. */
export function scorePercent(candidate: Candidate): number | null {
  const { score, total_questions: total } = candidate;
  return score === null || !total ? null : Math.floor((score * 100) / total);
}

/** Such as "5 of 6 (83%)", or null if there is no score yet. */
export function scoreText(candidate: Candidate): string | null {
  const percent = scorePercent(candidate);
  return percent === null
    ? null
    : `${candidate.score} of ${candidate.total_questions} (${percent}%)`;
}
