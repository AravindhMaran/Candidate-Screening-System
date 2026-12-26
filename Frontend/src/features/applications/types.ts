export interface Application {
  id: number;
  opening_id: number;
  opening_title: string;
  resume_id: number;
  applied_at: string;
  /** All the backend tells a candidate. It never says whether the resume matched. */
  next: "quiz" | "received";
}
