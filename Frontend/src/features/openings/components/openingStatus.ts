import { CircleDot, CircleSlash, PencilLine, RotateCcw, Send, Trash2 } from "lucide-react";

import type { AdminOpening } from "@/features/openings/types";

/** How each status looks, and what an admin can change it to. */
export const statuses = {
  draft: {
    label: "Draft",
    color: "amber",
    icon: PencilLine,
    change: { label: "Publish", icon: Send, next: "open" },
  },
  open: {
    label: "Open",
    color: "green",
    icon: CircleDot,
    change: { label: "Close opening", icon: CircleSlash, next: "closed" },
  },
  closed: {
    label: "Closed",
    color: "grey",
    icon: CircleSlash,
    change: { label: "Reopen", icon: RotateCcw, next: "open" },
  },
} as const;

const deleted = { label: "Deleted", color: "grey", icon: Trash2 } as const;

export function statusOf(opening: AdminOpening) {
  return opening.is_active ? statuses[opening.status] : deleted;
}

/** The backend refuses to publish an opening without at least one of each. */
export function isReady(opening: AdminOpening): boolean {
  return opening.skills.length > 0 && opening.question_count > 0;
}
