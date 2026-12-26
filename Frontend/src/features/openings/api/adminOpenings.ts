import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";

import type { AdminOpening, OpeningDetails, OpeningStatus } from "@/features/openings/types";
import { apiRequest } from "@/lib/apiClient";

export const adminOpeningsQuery = queryOptions({
  queryKey: ["adminOpenings"],
  queryFn: () => apiRequest<AdminOpening[]>("/admin/openings"),
});

export function adminOpeningQuery(id: string) {
  return queryOptions({
    queryKey: ["adminOpenings", id],
    queryFn: () => apiRequest<AdminOpening>(`/admin/openings/${id}`),
    // Never keep a copy: the edit form must start from what is saved now.
    gcTime: 0,
  });
}

function useOpeningMutation<Input, Result>(mutationFn: (input: Input) => Promise<Result>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSettled: () => queryClient.invalidateQueries({ queryKey: adminOpeningsQuery.queryKey }),
  });
}

/** Creates an opening, or changes the one with this id. */
export function useSaveOpening(id?: number) {
  return useOpeningMutation((details: OpeningDetails) =>
    id === undefined
      ? apiRequest<AdminOpening | null>("/admin/openings", { method: "POST", body: details })
      : apiRequest<AdminOpening | null>(`/admin/openings/${id}`, {
          method: "PATCH",
          body: details,
        }),
  );
}

interface OpeningChange {
  id: number;
  changes: { status: OpeningStatus } | { is_active: true };
}

/** Publishes, closes, reopens or restores. */
export function useChangeOpening() {
  return useOpeningMutation(({ id, changes }: OpeningChange) =>
    apiRequest(`/admin/openings/${id}`, { method: "PATCH", body: changes }),
  );
}

export function useDeleteOpening() {
  return useOpeningMutation(({ id, permanent }: { id: number; permanent: boolean }) =>
    apiRequest(`/admin/openings/${id}${permanent ? "?permanent=true" : ""}`, { method: "DELETE" }),
  );
}
