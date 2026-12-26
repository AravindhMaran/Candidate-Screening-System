export interface OpeningSkill {
  skill_id: number;
  name: string;
  is_required: boolean;
}

/** What candidates receive. */
export interface Opening {
  id: number;
  title: string;
  description: string;
  skills: OpeningSkill[];
}

export type OpeningStatus = "draft" | "open" | "closed";

/** What admins receive. */
export interface AdminOpening extends Opening {
  status: OpeningStatus;
  min_match_percent: number;
  pass_percent: number;
  time_limit_minutes: number;
  question_count: number;
  /** True once anyone has started the quiz. */
  questions_locked: boolean;
  is_active: boolean;
  created_at: string;
}

export interface OpeningDetails {
  title: string;
  description: string;
  min_match_percent: number;
  pass_percent: number;
  time_limit_minutes: number;
  skills: Pick<OpeningSkill, "skill_id" | "is_required">[];
}
