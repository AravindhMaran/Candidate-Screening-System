import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";

import type { Skill, SkillDetails } from "@/features/skills/types";
import { apiRequest } from "@/lib/apiClient";

export const skillsQuery = queryOptions({
  queryKey: ["skills"],
  queryFn: () => apiRequest<Skill[]>("/admin/skills"),
});

function useSkillMutation<T>(mutationFn: (input: T) => Promise<unknown>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSettled: () => queryClient.invalidateQueries({ queryKey: skillsQuery.queryKey }),
  });
}

/** Adds a skill, or changes the one with this id. */
export function useSaveSkill(id?: number) {
  return useSkillMutation((details: SkillDetails) =>
    id === undefined
      ? apiRequest("/admin/skills", { method: "POST", body: details })
      : apiRequest(`/admin/skills/${id}`, { method: "PATCH", body: details }),
  );
}

export function useRestoreSkill() {
  return useSkillMutation((id: number) =>
    apiRequest(`/admin/skills/${id}`, { method: "PATCH", body: { is_active: true } }),
  );
}

export function useDeleteSkill() {
  return useSkillMutation(({ id, permanent }: { id: number; permanent: boolean }) =>
    apiRequest(`/admin/skills/${id}${permanent ? "?permanent=true" : ""}`, { method: "DELETE" }),
  );
}
