import { queryOptions } from "@tanstack/react-query";

import type { Opening } from "@/features/openings/types";
import { apiRequest } from "@/lib/apiClient";

/** The candidate's side: open openings only. */
export const openingsQuery = queryOptions({
  queryKey: ["openings"],
  queryFn: () => apiRequest<Opening[]>("/openings"),
});

export function openingQuery(id: string) {
  return queryOptions({
    queryKey: ["openings", id],
    queryFn: () => apiRequest<Opening>(`/openings/${id}`),
  });
}
