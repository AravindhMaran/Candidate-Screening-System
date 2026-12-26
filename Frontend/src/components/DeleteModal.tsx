import type { ReactNode } from "react";

import { Button } from "@/components/Button";
import { Message } from "@/components/Message";
import { Modal, ModalActions } from "@/components/Modal";

interface DeleteModalProps {
  title: string;
  /** What will be lost. */
  children: ReactNode;
  error: Error | null;
  isDeleting: boolean;
  onConfirm: () => void;
  onClose: () => void;
}

/** Asks before deleting something permanently. */
export function DeleteModal(props: DeleteModalProps) {
  return (
    <Modal title={props.title} onClose={props.onClose}>
      <p className="break-words">{props.children}</p>
      {props.error && (
        <div className="mt-4">
          <Message kind="error">{props.error.message}</Message>
        </div>
      )}
      <ModalActions>
        <Button variant="secondary" onClick={props.onClose}>
          Cancel
        </Button>
        <Button variant="danger" disabled={props.isDeleting} onClick={props.onConfirm}>
          Delete permanently
        </Button>
      </ModalActions>
    </Modal>
  );
}
