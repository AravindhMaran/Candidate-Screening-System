import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { type ReactNode, useState } from "react";

import { currentUserQuery } from "@/features/auth/api/auth";
import { ApiError } from "@/lib/apiClient";

function createQueryClient(): QueryClient {
  // If a session ends or a role changes while someone is working, send them to the right page.
  const onError = (error: Error) => {
    if (!(error instanceof ApiError)) return;
    if (error.status === 401) queryClient.setQueryData(currentUserQuery.queryKey, null);
    if (error.code === "ADMINS_ONLY") {
      void queryClient.invalidateQueries({ queryKey: currentUserQuery.queryKey });
    }
  };
  const queryClient = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    // Showing the error at once with a "Try again" button is clearer than waiting for retries.
    defaultOptions: { queries: { retry: false } },
  });
  return queryClient;
}

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(createQueryClient);
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
