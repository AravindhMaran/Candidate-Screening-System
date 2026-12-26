import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";

import type { Application } from "@/features/applications/types";
import { apiRequest } from "@/lib/apiClient";

export const applicationsQuery = queryOptions({
  queryKey: ["applications"],
  queryFn: () => apiRequest<Application[]>("/applications"),
});

export function applicationQuery(id: string) {
  return queryOptions({
    queryKey: ["applications", id],
    queryFn: () => apiRequest<Application>(`/applications/${id}`),
  });
}

/** Uploads a resume, which applies for the opening in one step. */
export function useApply(openingId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return apiRequest<Application>(`/openings/${openingId}/applications`, {
        method: "POST",
        body: form,
      });
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: applicationsQuery.queryKey }),
  });
}
