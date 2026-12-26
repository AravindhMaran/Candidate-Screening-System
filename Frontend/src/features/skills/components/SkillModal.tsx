import { type FormEvent, useState } from "react";

import { Button } from "@/components/Button";
import { Input } from "@/components/Input";
import { Message } from "@/components/Message";
import { Modal, ModalActions } from "@/components/Modal";
import { useSaveSkill } from "@/features/skills/api/skills";
import type { Skill } from "@/features/skills/types";

/** Adds a skill, or edits the one given. */
export function SkillModal({ skill, onClose }: { skill?: Skill; onClose: () => void }) {
  const [name, setName] = useState(skill?.name ?? "");
  const [aliases, setAliases] = useState(skill?.aliases.join(", ") ?? "");
  const saveSkill = useSaveSkill(skill?.id);

  function save(event: FormEvent) {
    event.preventDefault();
    const names = aliases.split(",").map((alias) => alias.trim());
    saveSkill.mutate({ name, aliases: names.filter(Boolean) }, { onSuccess: onClose });
  }

  return (
    <Modal title={skill ? "Edit skill" : "Add a skill"} onClose={onClose}>
      <form onSubmit={save} className="space-y-4">
        <Input
          label="Name"
          required
          maxLength={100}
          pattern="[^,]*\S[^,]*"
          title="Enter one name, without commas"
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
        <Input
          label="Other names (optional)"
          hint="Separate them with commas, for example: JS, ECMAScript. Any of them in a resume counts as this skill."
          value={aliases}
          onChange={(event) => setAliases(event.target.value)}
        />
        {saveSkill.error && <Message kind="error">{saveSkill.error.message}</Message>}
        <ModalActions>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={saveSkill.isPending}>
            Save
          </Button>
        </ModalActions>
      </form>
    </Modal>
  );
}
