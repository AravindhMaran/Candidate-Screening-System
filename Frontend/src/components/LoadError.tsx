import { RotateCw } from "lucide-react";

import { Button } from "@/components/Button";
import { Message } from "@/components/Message";

/** Shown in place of content that could not be loaded. */
export function LoadError({ error, onRetry }: { error: Error; onRetry: () => void }) {
  return (
    <div className="max-w-lg space-y-3 py-2">
      <Message kind="error">{error.message}</Message>
      <Button variant="secondary" onClick={onRetry}>
        <RotateCw aria-hidden="true" />
        Try again
      </Button>
    </div>
  );
}
