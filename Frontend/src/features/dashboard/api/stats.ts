import { queryOptions } from "@tanstack/react-query";

import type { Stats } from "@/features/dashboard/types";
import { apiRequest } from "@/lib/apiClient";

export const statsQuery = queryOptions({
  queryKey: ["stats"],
  queryFn: () => apiRequest<Stats>("/admin/stats"),
});
