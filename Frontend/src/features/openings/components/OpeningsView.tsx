import { ArrowLeft, Briefcase, Plus } from "lucide-react";
import { type ReactNode, useState } from "react";

import { ButtonLink } from "@/components/Button";
import { DeleteModal } from "@/components/DeleteModal";
import { Empty } from "@/components/Empty";
import { Message } from "@/components/Message";
import { ShowDeleted } from "@/components/ShowDeleted";
import { useChangeOpening, useDeleteOpening } from "@/features/openings/api/adminOpenings";
import { OpeningActions } from "@/features/openings/components/OpeningActions";
import { OpeningDetail } from "@/features/openings/components/OpeningDetail";
import { OpeningList } from "@/features/openings/components/OpeningList";
import type { AdminOpening } from "@/features/openings/types";

interface OpeningsViewProps {
  openings: AdminOpening[];
  /** The one the admin chose. Until then, a wide screen shows the first and a phone the list. */
  selectedId?: number;
  onSelect: (id?: number) => void;
  applicationCounts: Map<number, number>;
  renderProgress: (openingId: number) => ReactNode;
}

/** The list, with the chosen opening beside it. A phone shows one or the other. */
export function OpeningsView(props: OpeningsViewProps) {
  const { openings, selectedId, onSelect } = props;
  const [showDeleted, setShowDeleted] = useState(false);
  const [openingToDelete, setOpeningToDelete] = useState<AdminOpening | null>(null);
  const changeOpening = useChangeOpening();
  const deleteOpening = useDeleteOpening();
  const deleteForever = useDeleteOpening();
  const isSaving = changeOpening.isPending || deleteOpening.isPending || deleteForever.isPending;
  const error = changeOpening.error ?? deleteOpening.error;

  const visible = openings.filter((opening) => showDeleted || opening.is_active);
  const selected = visible.find((opening) => opening.id === selectedId);
  const shown = selected ?? visible[0];
  const justDeleted =
    !showDeleted &&
    deleteOpening.isSuccess &&
    openings.find((opening) => opening.id === deleteOpening.variables.id && !opening.is_active);

  /** Forget the result of an earlier action before doing something else. */
  function reset() {
    changeOpening.reset();
    deleteOpening.reset();
    deleteForever.reset();
  }

  function change(id: number, changes: Parameters<typeof changeOpening.mutate>[0]["changes"]) {
    reset();
    changeOpening.mutate({ id, changes });
  }

  function select(id?: number) {
    reset();
    onSelect(id);
  }

  return (
    <div className="grid grid-cols-1 flex-1 lg:pane-height lg:flex-none lg:grid-cols-[21.5rem_minmax(0,1fr)]">
      <section
        aria-label="All openings"
        className={`flex-col bg-sunken lg:flex lg:overflow-y-auto lg:border-r lg:border-line ${selected ? "hidden" : "flex"}`}
      >
        <div className="flex items-center justify-between gap-3 py-3.5 pr-4 pl-4 sm:pl-6">
          <h1 className="page-title">Job openings</h1>
          <ButtonLink variant={shown ? "secondary" : "primary"} to="/admin/openings/new">
            <Plus aria-hidden="true" />
            New opening
          </ButtonLink>
        </div>
        {justDeleted && (
          <div className="px-4 pb-3">
            <Message kind="success">
              {justDeleted.title} was deleted. To restore it, turn on “Show deleted”.
            </Message>
          </div>
        )}
        {visible.length > 0 && (
          <OpeningList
            openings={visible}
            shownId={shown?.id}
            applicationCounts={props.applicationCounts}
            onSelect={select}
          />
        )}
        <div className="mt-auto border-t border-line px-4 py-3.5 text-muted sm:px-6">
          <ShowDeleted checked={showDeleted} onChange={setShowDeleted} />
        </div>
      </section>

      <div
        className={`gutter bg-surface py-5 lg:block lg:overflow-y-auto lg:px-9 lg:py-6 ${selected || !shown ? "" : "hidden"}`}
      >
        {selected && (
          <button
            type="button"
            onClick={() => select()}
            className="focus-ring mb-3 flex cursor-pointer items-center gap-1.5 rounded-sm text-sm text-link hover:underline lg:hidden"
          >
            <ArrowLeft aria-hidden="true" className="size-3.5" />
            All openings
          </button>
        )}
        {error && (
          <div className="mb-5">
            <Message kind="error">{error.message}</Message>
          </div>
        )}
        {shown ? (
          <OpeningDetail
            opening={shown}
            progress={props.renderProgress(shown.id)}
            actions={
              <OpeningActions
                opening={shown}
                isSaving={isSaving}
                onChangeStatus={(status) => change(shown.id, { status })}
                onRestore={() => change(shown.id, { is_active: true })}
                onDelete={() => {
                  reset();
                  deleteOpening.mutate({ id: shown.id, permanent: false });
                }}
                onDeleteForever={() => {
                  reset();
                  setOpeningToDelete(shown);
                }}
              />
            }
          />
        ) : (
          <Empty icon={Briefcase}>
            No openings to show. Create one, add its quiz questions, then publish it.
          </Empty>
        )}
      </div>

      {openingToDelete && (
        <DeleteModal
          title="Delete this opening permanently?"
          error={deleteForever.error}
          isDeleting={deleteForever.isPending}
          onConfirm={() =>
            deleteForever.mutate(
              { id: openingToDelete.id, permanent: true },
              { onSuccess: () => setOpeningToDelete(null) },
            )
          }
          onClose={() => setOpeningToDelete(null)}
        >
          This removes <strong>{openingToDelete.title}</strong> with its questions, applications,
          resumes and quiz results. It cannot be undone.
        </DeleteModal>
      )}
    </div>
  );
}
