import { keepPreviousData, queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";

import type { Candidate, CandidateDetails } from "@/features/candidates/types";
import { apiRequest } from "@/lib/apiClient";

export type MatchFilter = "all" | "matched" | "unmatched";

const filters = { all: "", matched: "?matched=true", unmatched: "?matched=false" };

export function candidatesQuery(openingId: string, filter: MatchFilter) {
  return queryOptions({
    queryKey: ["candidates", "list", openingId, filter],
    queryFn: () =>
      apiRequest<Candidate[]>(`/admin/openings/${openingId}/applications${filters[filter]}`),
    // Keep the old list on screen while a new filter loads.
    placeholderData: keepPreviousData,
  });
}

export function candidateQuery(id: string) {
  return queryOptions({
    queryKey: ["candidates", id],
    queryFn: () => apiRequest<CandidateDetails>(`/admin/applications/${id}`),
    // Never keep a copy: the form for corrections must start from what is saved now.
    gcTime: 0,
  });
}

export function useAllowQuiz(id: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiRequest(`/admin/applications/${id}/allow-quiz`, { method: "POST" }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["candidates"] }),
  });
}

export function useDeleteApplication(id: number) {
  return useMutation({
    mutationFn: ({ permanent }: { permanent: boolean }) =>
      apiRequest(`/admin/applications/${id}${permanent ? "?permanent=true" : ""}`, {
        method: "DELETE",
      }),
  });
}
