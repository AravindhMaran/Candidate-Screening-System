import { useQuery } from "@tanstack/react-query";
import { Navigate } from "react-router";

import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { currentUserQuery } from "@/features/auth/api/auth";

/** Not a real page: sends each person to their own starting page. */
export function HomePage() {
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
  return <Navigate to={user.role === "admin" ? "/admin/dashboard" : "/openings"} replace />;
}
