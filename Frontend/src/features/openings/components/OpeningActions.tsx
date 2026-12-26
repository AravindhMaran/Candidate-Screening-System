import { FileUp, ListChecks, Pencil, RotateCcw, Send, Trash2, Users } from "lucide-react";

import { Button, ButtonLink } from "@/components/Button";
import { Menu, type MenuItem } from "@/components/Menu";
import { isReady, statuses } from "@/features/openings/components/openingStatus";
import type { AdminOpening, OpeningStatus } from "@/features/openings/types";

interface OpeningActionsProps {
  opening: AdminOpening;
  isSaving: boolean;
  onChangeStatus: (status: OpeningStatus) => void;
  onDelete: () => void;
  onRestore: () => void;
  onDeleteForever: () => void;
}

/** The next step as a button, and everything else in the menu. */
export function OpeningActions({ opening, isSaving, ...props }: OpeningActionsProps) {
  const url = `/admin/openings/${opening.id}`;
  const menuLabel = `More actions for ${opening.title}`;

  if (!opening.is_active) {
    const deleteForever: MenuItem = {
      label: "Delete permanently",
      icon: Trash2,
      danger: true,
      onSelect: props.onDeleteForever,
    };
    return (
      <div className="flex items-center gap-1.5">
        <Button disabled={isSaving} onClick={props.onRestore}>
          <RotateCcw aria-hidden="true" />
          Restore
        </Button>
        <Menu label={menuLabel} disabled={isSaving} items={[deleteForever]} />
      </div>
    );
  }

  const { change } = statuses[opening.status];
  const isDraft = opening.status === "draft";
  const canPublish = isDraft && isReady(opening);
  const needsQuestions = isDraft && opening.question_count === 0;

  const items: MenuItem[] = [];
  if (!needsQuestions) items.push({ label: "Questions", icon: ListChecks, to: `${url}/questions` });
  if (isDraft) items.push({ label: "Candidates", icon: Users, to: `${url}/candidates` });
  if (!canPublish) {
    items.push({
      label: change.label,
      icon: change.icon,
      onSelect: () => props.onChangeStatus(change.next),
    });
  }
  items.push({ label: "Delete", icon: Trash2, danger: true, onSelect: props.onDelete });

  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {canPublish && (
        <Button disabled={isSaving} onClick={() => props.onChangeStatus("open")}>
          <Send aria-hidden="true" />
          Publish
        </Button>
      )}
      {needsQuestions && (
        <ButtonLink to={`${url}/questions`}>
          <FileUp aria-hidden="true" />
          Add questions
        </ButtonLink>
      )}
      {!isDraft && (
        <ButtonLink to={`${url}/candidates`}>
          <Users aria-hidden="true" />
          View candidates
        </ButtonLink>
      )}
      <ButtonLink variant="secondary" to={url}>
        <Pencil aria-hidden="true" />
        Edit
      </ButtonLink>
      <Menu label={menuLabel} disabled={isSaving} items={items} />
    </div>
  );
}
