import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";

import type { Quiz, RuleBreak } from "@/features/quiz/types";
import { ApiError, apiRequest } from "@/lib/apiClient";

export function quizQuery(applicationId: string) {
  return queryOptions({
    queryKey: ["quiz", applicationId],
    queryFn: () => apiRequest<Quiz>(`/applications/${applicationId}/quiz`),
    // Always load the quiz as it is now, but never replace an answer that is still being saved.
    gcTime: 0,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
}

/** Try again if the connection dropped, but not if the backend refused. */
function retry(failures: number, error: Error): boolean {
  return failures < 3 && error instanceof ApiError && error.status === 0;
}

export function useStartQuiz(applicationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () =>
      apiRequest<Quiz>(`/applications/${applicationId}/quiz/start`, { method: "POST" }),
    onSuccess: (quiz) => queryClient.setQueryData(quizQuery(applicationId).queryKey, quiz),
  });
}

/** Answers and submitting share this, so they reach the backend one at a time and in order. */
const inOrder = { id: "quiz-answers" };

interface Answer {
  questionId: number;
  optionId: number;
}

export function useSaveAnswer(applicationId: string) {
  const queryClient = useQueryClient();
  const { queryKey } = quizQuery(applicationId);
  const showAnswer = ({ questionId, optionId }: Answer) =>
    queryClient.setQueryData(
      queryKey,
      (quiz) =>
        quiz && {
          ...quiz,
          questions: quiz.questions.map((question) =>
            question.id === questionId ? { ...question, selected_option_id: optionId } : question,
          ),
        },
      // Keep the time this quiz was loaded, because the timer counts from it.
      { updatedAt: queryClient.getQueryState(queryKey)?.dataUpdatedAt },
    );

  return useMutation({
    scope: inOrder,
    retry,
    mutationFn: ({ questionId, optionId }: Answer) =>
      apiRequest<null>(`/applications/${applicationId}/quiz/answers/${questionId}`, {
        method: "PUT",
        body: { option_id: optionId },
      }),
    // Show the choice at once.
    onMutate: showAnswer,
    // Show it again, in case an earlier answer failed and the quiz was reloaded in between.
    onSuccess: (_, answer) => showAnswer(answer),
    // Go back to what is really saved. This also shows if the quiz has ended.
    onError: () => queryClient.invalidateQueries({ queryKey }),
  });
}

export function useSubmitQuiz(applicationId: string) {
  const queryClient = useQueryClient();
  const { queryKey } = quizQuery(applicationId);
  return useMutation({
    scope: inOrder,
    retry,
    mutationFn: () =>
      apiRequest<Quiz>(`/applications/${applicationId}/quiz/submit`, { method: "POST" }),
    onSuccess: (quiz) => queryClient.setQueryData(queryKey, quiz),
    onError: () => queryClient.invalidateQueries({ queryKey }),
  });
}

export function useReportRuleBreak(applicationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    retry,
    mutationFn: (event_type: RuleBreak) =>
      apiRequest<{ result: "warning" | "blocked" | "ignored" }>(
        `/applications/${applicationId}/quiz/events`,
        { method: "POST", body: { event_type } },
      ),
    onSuccess: ({ result }) => {
      if (result === "blocked") {
        void queryClient.invalidateQueries({ queryKey: quizQuery(applicationId).queryKey });
      }
    },
  });
}
