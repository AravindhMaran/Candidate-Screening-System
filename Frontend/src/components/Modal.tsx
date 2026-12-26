import { type ReactNode, useEffect, useId, useRef } from "react";

interface ModalProps {
  title: string;
  onClose: () => void;
  wide?: boolean;
  children: ReactNode;
}

/** Show it by rendering it. Escape closes it, and focus stays inside while it is open. */
export function Modal({ title, onClose, wide = false, children }: ModalProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
  }, []);

  return (
    <dialog
      ref={dialog}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      className={`m-auto w-[calc(100%-2rem)] rounded-lg border border-edge bg-surface p-5 text-ink shadow-2xl shadow-black/30 backdrop:bg-black/55 sm:p-6 ${wide ? "max-w-2xl" : "max-w-lg"}`}
    >
      <h2 id={titleId} className="mb-3 text-[1.0625rem] leading-snug font-bold">
        {title}
      </h2>
      {children}
    </dialog>
  );
}

/** The buttons at the end of a dialog, with the main one last. */
export function ModalActions({ children }: { children: ReactNode }) {
  return <div className="mt-6 flex flex-wrap justify-end gap-2">{children}</div>;
}
