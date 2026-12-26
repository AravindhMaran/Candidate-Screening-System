export interface Totals {
  applications: number;
  matched: number;
  /** Quizzes that have ended in any way, including blocked ones. */
  finished: number;
  passed: number;
  blocked: number;
}

/** Deleted openings and applications are not counted. */
export interface Stats extends Totals {
  open_openings: number;
  openings: (Totals & { id: number; title: string; status: "draft" | "open" | "closed" })[];
}
