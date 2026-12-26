import { CircleCheck, Pencil, Trash2 } from "lucide-react";
import { useState } from "react";

import { Button, ButtonLink } from "@/components/Button";
import { Menu } from "@/components/Menu";
import { Message } from "@/components/Message";
import { Modal, ModalActions } from "@/components/Modal";
import { useAllowQuiz, useDeleteApplication } from "@/features/candidates/api/candidates";
import type { CandidateDetails } from "@/features/candidates/types";

interface CandidateActionsProps {
  candidate: CandidateDetails;
  onDeleted: () => void;
}

export function CandidateActions({ candidate, onDeleted }: CandidateActionsProps) {
  const [isDeleting, setIsDeleting] = useState(false);
  const allowQuiz = useAllowQuiz(candidate.id);
  const deleteApplication = useDeleteApplication(candidate.id);
  const remove = (permanent: boolean) =>
    deleteApplication.mutate({ permanent }, { onSuccess: onDeleted });

  return (
    <>
      {candidate.is_active && !candidate.can_take_quiz && (
        <Button disabled={allowQuiz.isPending} onClick={() => allowQuiz.mutate()}>
          <CircleCheck aria-hidden="true" />
          Allow the quiz
        </Button>
      )}
      <ButtonLink variant="secondary" to={`/admin/applications/${candidate.id}/edit`}>
        <Pencil aria-hidden="true" />
        Correct details
      </ButtonLink>
      <Menu
        label={`More actions for ${candidate.full_name}`}
        items={[
          {
            label: "Delete application",
            icon: Trash2,
            danger: true,
            onSelect: () => {
              deleteApplication.reset();
              setIsDeleting(true);
            },
          },
        ]}
      />
      {allowQuiz.error && (
        <div className="basis-full">
          <Message kind="error">{allowQuiz.error.message}</Message>
        </div>
      )}

      {isDeleting && (
        <Modal title="Delete this application?" onClose={() => setIsDeleting(false)}>
          <div className="space-y-3">
            {candidate.is_active && (
              <p>
                <strong>Delete</strong> hides it from the candidate, who cannot apply again. You can
                still see it under “Show deleted”, but you cannot undo this.
              </p>
            )}
            <p>
              <strong>Delete permanently</strong> removes the application, resume and quiz result
              for good. The candidate can then apply again.
            </p>
            {deleteApplication.error && (
              <Message kind="error">{deleteApplication.error.message}</Message>
            )}
          </div>
          <ModalActions>
            <Button variant="secondary" onClick={() => setIsDeleting(false)}>
              Cancel
            </Button>
            {candidate.is_active && (
              <Button
                variant="secondary"
                disabled={deleteApplication.isPending}
                onClick={() => remove(false)}
              >
                Delete
              </Button>
            )}
            <Button
              variant="danger"
              disabled={deleteApplication.isPending}
              onClick={() => remove(true)}
            >
              Delete permanently
            </Button>
          </ModalActions>
        </Modal>
      )}
    </>
  );
}
