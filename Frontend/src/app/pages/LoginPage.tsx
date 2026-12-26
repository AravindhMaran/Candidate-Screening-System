import { useQuery } from "@tanstack/react-query";
import { Navigate, useSearchParams } from "react-router";

import { Brand } from "@/components/Brand";
import { Message } from "@/components/Message";
import { ThemeToggle } from "@/components/ThemeToggle";
import { currentUserQuery } from "@/features/auth/api/auth";
import { GoogleButton } from "@/features/auth/components/GoogleButton";

const errorMessages: Record<string, string> = {
  ACCOUNT_DEACTIVATED: "This account has been deactivated. Please contact the admin.",
  EMAIL_NOT_VERIFIED: "Your Google email address is not verified. Verify it, then try again.",
};
const defaultError = "We could not sign you in. Please try again.";

export function LoginPage() {
  const { data: user } = useQuery(currentUserQuery);
  const [params] = useSearchParams();
  const errorCode = params.get("error");

  if (user) return <Navigate to="/" replace />;
  return (
    <main className="relative grid min-h-dvh place-items-center px-4 py-16">
      <div className="absolute top-2 right-4 sm:right-6">
        <ThemeToggle />
      </div>
      <div className="w-full max-w-md overflow-hidden rounded-lg border border-line bg-surface">
        <div className="border-b border-line bg-sunken px-6 py-4 sm:px-8">
          <Brand />
        </div>
        <div className="space-y-6 px-6 py-7 sm:px-8 sm:py-8">
          <div>
            <h1 className="text-2xl leading-tight font-bold tracking-tight">Welcome!</h1>
            <p className="mt-1.5 text-muted">Please sign in to continue.</p>
          </div>
          {errorCode && <Message kind="error">{errorMessages[errorCode] ?? defaultError}</Message>}
          <GoogleButton />
        </div>
      </div>
    </main>
  );
}
