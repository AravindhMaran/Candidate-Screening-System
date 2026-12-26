import { useMutation, useQueryClient } from "@tanstack/react-query";

import { currentUserQuery, signOut } from "@/features/auth/api/auth";

export function useSignOut() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: signOut,
    onSuccess: () => {
      // Forget everything loaded for this user before anyone else signs in.
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== "currentUser" });
      queryClient.setQueryData(currentUserQuery.queryKey, null);
    },
  });
}
