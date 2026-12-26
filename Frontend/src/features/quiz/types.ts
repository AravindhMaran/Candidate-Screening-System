export interface QuizQuestion {
  id: number;
  question_text: string;
  options: { id: number; option_text: string }[];
  selected_option_id: number | null;
}

/** All the backend tells a candidate. It never sends the score or the correct answers. */
export interface Quiz {
  status: "not_started" | "in_progress" | "submitted" | "expired" | "blocked";
  opening_title: string;
  question_count: number;
  time_limit_minutes: number | null;
  seconds_left: number | null;
  /** True after the first broken rule. The next one ends the quiz. */
  warning_used: boolean;
  questions: QuizQuestion[];
}

export type RuleBreak = "left_page" | "right_click" | "copy_paste";
