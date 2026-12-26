import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";

import type { User, UserChanges } from "@/features/users/types";
import { apiRequest } from "@/lib/apiClient";

export const usersQuery = queryOptions({
  queryKey: ["users"],
  queryFn: () => apiRequest<User[]>("/admin/users"),
});

export function useUpdateUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, changes }: { id: number; changes: UserChanges }) =>
      apiRequest<User>(`/admin/users/${id}`, { method: "PATCH", body: changes }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: usersQuery.queryKey }),
  });
}

export function useDeleteUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: number) =>
      apiRequest<null>(`/admin/users/${id}?permanent=true`, { method: "DELETE" }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: usersQuery.queryKey }),
  });
}
