export interface QuestionOption {
  label: string;
  option_text: string;
  is_correct: boolean;
}

export interface Question {
  id: number;
  question_text: string;
  options: QuestionOption[];
  is_active: boolean;
}

export type QuestionChanges = Partial<Omit<Question, "id">>;

export interface RowMessage {
  row: number;
  message: string;
}

/** What was found in an Excel file. Nothing has been saved yet. */
export interface ImportPreview {
  questions: { row: number; question_text: string; options: QuestionOption[] }[];
  errors: RowMessage[];
  warnings: RowMessage[];
}
