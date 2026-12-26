import { Pencil, RotateCcw, Trash2 } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import { DeleteModal } from "@/components/DeleteModal";
import { Menu } from "@/components/Menu";
import { Message } from "@/components/Message";
import { Cell, Row, RowActions, Table } from "@/components/Table";
import { useDeleteSkill, useRestoreSkill } from "@/features/skills/api/skills";
import { SkillModal } from "@/features/skills/components/SkillModal";
import type { Skill } from "@/features/skills/types";

export function SkillsTable({ skills }: { skills: Skill[] }) {
  const [skillToEdit, setSkillToEdit] = useState<Skill | null>(null);
  const [skillToDelete, setSkillToDelete] = useState<Skill | null>(null);
  const deleteSkill = useDeleteSkill();
  const deleteForever = useDeleteSkill();
  const restoreSkill = useRestoreSkill();
  const isSaving = deleteSkill.isPending || deleteForever.isPending || restoreSkill.isPending;
  const error = deleteSkill.error ?? restoreSkill.error;

  /** Clears any error left by an earlier action, then runs this one. */
  const fresh = (run: () => void) => () => {
    deleteSkill.reset();
    deleteForever.reset();
    restoreSkill.reset();
    run();
  };

  return (
    <div className="space-y-4">
      {error && <Message kind="error">{error.message}</Message>}
      <Table headings={["Skill", "Other names", "Actions"]}>
        {skills.map((skill) => (
          <Row key={skill.id}>
            <Cell isHalf className="font-semibold md:w-[28%]">
              {skill.is_active ? (
                skill.name
              ) : (
                <>
                  <span className="mr-3">{skill.name}</span>
                  <Badge color="grey" icon={Trash2}>
                    Deleted
                  </Badge>
                </>
              )}
            </Cell>
            <Cell
              isHalf
              className={`text-muted ${skill.aliases.length === 0 ? "max-md:hidden" : ""}`}
            >
              {skill.aliases.join(", ")}
            </Cell>
            <Cell isHalf className="max-md:col-start-2 max-md:row-span-2 max-md:row-start-1">
              <RowActions>
                {skill.is_active ? (
                  <Button
                    variant="secondary"
                    disabled={isSaving}
                    onClick={fresh(() => setSkillToEdit(skill))}
                  >
                    <Pencil aria-hidden="true" />
                    Edit
                  </Button>
                ) : (
                  <Button
                    variant="secondary"
                    disabled={isSaving}
                    onClick={fresh(() => restoreSkill.mutate(skill.id))}
                  >
                    <RotateCcw aria-hidden="true" />
                    Restore
                  </Button>
                )}
                <Menu
                  label={`More actions for ${skill.name}`}
                  disabled={isSaving}
                  items={[
                    {
                      label: skill.is_active ? "Delete" : "Delete permanently",
                      icon: Trash2,
                      danger: true,
                      onSelect: fresh(() =>
                        skill.is_active
                          ? deleteSkill.mutate({ id: skill.id, permanent: false })
                          : setSkillToDelete(skill),
                      ),
                    },
                  ]}
                />
              </RowActions>
            </Cell>
          </Row>
        ))}
      </Table>

      {skillToEdit && <SkillModal skill={skillToEdit} onClose={() => setSkillToEdit(null)} />}
      {skillToDelete && (
        <DeleteModal
          title="Delete this skill permanently?"
          error={deleteForever.error}
          isDeleting={deleteForever.isPending}
          onConfirm={() =>
            deleteForever.mutate(
              { id: skillToDelete.id, permanent: true },
              { onSuccess: () => setSkillToDelete(null) },
            )
          }
          onClose={() => setSkillToDelete(null)}
        >
          This removes <strong>{skillToDelete.name}</strong> and its other names. It cannot be
          undone.
        </DeleteModal>
      )}
    </div>
  );
}
