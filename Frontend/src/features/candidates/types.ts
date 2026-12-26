import type { ResumeDetails } from "@/types/resume";

export type QuizStatus = "in_progress" | "submitted" | "expired" | "blocked";

export interface Candidate {
  id: number;
  /** The name in the resume, and the email they signed in with. */
  full_name: string;
  email: string;
  applied_at: string;
  match_percent: number;
  is_matched: boolean;
  /** Matched, or allowed by an admin. */
  can_take_quiz: boolean;
  /** Null until they start. */
  quiz_status: QuizStatus | null;
  /** Null until the quiz ends. */
  score: number | null;
  total_questions: number | null;
  has_passed: boolean | null;
  is_active: boolean;
}

export interface QuizReviewData {
  started_at: string;
  ended_at: string | null;
  answers: {
    question_text: string;
    options: { option_text: string; is_correct: boolean; is_selected: boolean }[];
  }[];
  rule_breaks: { event_type: "left_page" | "right_click" | "copy_paste"; created_at: string }[];
}

export interface CandidateDetails extends Candidate {
  opening_id: number;
  opening_title: string;
  min_match_percent: number;
  pass_percent: number;
  skills: { skill_name: string; is_required: boolean; is_found: boolean }[];
  allowed_by: string | null;
  allowed_at: string | null;
  quiz: QuizReviewData | null;
  resume: ResumeDetails;
}
