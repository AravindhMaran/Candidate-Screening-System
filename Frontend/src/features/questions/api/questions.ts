import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";

import type { ImportPreview, Question, QuestionChanges } from "@/features/questions/types";
import { apiRequest } from "@/lib/apiClient";

/** Downloaded by the browser as a normal link. */
export const TEMPLATE_URL = "/api/v1/admin/questions/template";

export function questionsQuery(openingId: number) {
  return queryOptions({
    queryKey: ["questions", openingId],
    queryFn: () => apiRequest<Question[]>(`/admin/openings/${openingId}/questions`),
  });
}

function asForm(file: File): FormData {
  const form = new FormData();
  form.append("file", file);
  return form;
}

/** Checks a file without saving anything. */
export function usePreviewImport(openingId: number) {
  return useMutation({
    mutationFn: (file: File) =>
      apiRequest<ImportPreview>(`/admin/openings/${openingId}/questions/preview`, {
        method: "POST",
        body: asForm(file),
      }),
  });
}

function useQuestionMutation<T, R>(mutationFn: (input: T) => Promise<R>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["questions"] }),
  });
}

/** Saves the questions in a file, replacing any the opening already has. */
export function useImportQuestions(openingId: number) {
  return useQuestionMutation((file: File) =>
    apiRequest<Question[]>(`/admin/openings/${openingId}/questions/import`, {
      method: "POST",
      body: asForm(file),
    }),
  );
}

export function useUpdateQuestion() {
  return useQuestionMutation(({ id, changes }: { id: number; changes: QuestionChanges }) =>
    apiRequest<Question>(`/admin/questions/${id}`, { method: "PATCH", body: changes }),
  );
}

export function useDeleteQuestion() {
  return useQuestionMutation(({ id, permanent }: { id: number; permanent: boolean }) =>
    apiRequest<null>(`/admin/questions/${id}${permanent ? "?permanent=true" : ""}`, {
      method: "DELETE",
    }),
  );
}
