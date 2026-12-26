import { queryOptions } from "@tanstack/react-query";

import type { CurrentUser } from "@/features/auth/types";
import { ApiError, apiRequest } from "@/lib/apiClient";

/** A full page visit, not a request: the backend sends the browser on to Google. */
export const GOOGLE_LOGIN_URL = "/api/v1/auth/google/login";

/** The signed-in user, or null for a visitor. */
export const currentUserQuery = queryOptions({
  queryKey: ["currentUser"],
  queryFn: async (): Promise<CurrentUser | null> => {
    try {
      return await apiRequest<CurrentUser>("/auth/me");
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return null;
      throw error;
    }
  },
  staleTime: 60_000,
});

export function signOut(): Promise<null> {
  return apiRequest("/auth/logout", { method: "POST" });
}
