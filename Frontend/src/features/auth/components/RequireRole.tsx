import { useQuery } from "@tanstack/react-query";
import { Navigate, Outlet } from "react-router";

import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { currentUserQuery } from "@/features/auth/api/auth";
import type { Role } from "@/features/auth/types";

/** Sends people to the right place. The backend does the real permission checks. */
export function RequireRole({ role }: { role: Role }) {
  const { data: user, isPending, error, refetch } = useQuery(currentUserQuery);

  if (user === undefined) {
    return (
      <main className="gutter py-6">
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
      </main>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== role) return <Navigate to="/" replace />;
  return <Outlet />;
}
