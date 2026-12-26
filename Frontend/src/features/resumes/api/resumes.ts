import { queryOptions, useMutation } from "@tanstack/react-query";

import { apiRequest } from "@/lib/apiClient";
import type { ResumeDetails } from "@/types/resume";

export function resumeQuery(id: string) {
  return queryOptions({
    queryKey: ["resumes", id],
    queryFn: () => apiRequest<ResumeDetails>(`/resumes/${id}`),
  });
}

/** Downloaded by the browser as a normal link. */
export function resumeFileUrl(id: number): string {
  return `/api/v1/resumes/${id}/file`;
}

/** The same file, for admins. */
export function adminResumeFileUrl(id: number): string {
  return `/api/v1/admin/resumes/${id}/file`;
}

export type ResumeCorrections = Omit<ResumeDetails, "id" | "original_filename" | "created_at">;

export function useCorrectResume(id: number) {
  return useMutation({
    mutationFn: (corrections: ResumeCorrections) =>
      apiRequest<ResumeDetails>(`/admin/resumes/${id}`, { method: "PATCH", body: corrections }),
  });
}
