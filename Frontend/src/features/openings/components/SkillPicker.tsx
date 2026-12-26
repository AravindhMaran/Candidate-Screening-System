import { Plus, X } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/Button";
import { Checkbox } from "@/components/Checkbox";
import { Select } from "@/components/Input";
import type { OpeningSkill } from "@/features/openings/types";

interface SkillPickerProps {
  /** Every skill that can be chosen. */
  options: { id: number; name: string }[];
  chosen: OpeningSkill[];
  onChange: (chosen: OpeningSkill[]) => void;
}

export function SkillPicker({ options, chosen, onChange }: SkillPickerProps) {
  const [selectedId, setSelectedId] = useState("");
  const available = options.filter((option) => !chosen.some((s) => s.skill_id === option.id));

  function add() {
    const option = available.find(({ id }) => String(id) === selectedId);
    if (!option) return;
    onChange([...chosen, { skill_id: option.id, name: option.name, is_required: true }]);
    setSelectedId("");
  }

  return (
    <fieldset className="min-w-0">
      <legend className="section-title">Skills</legend>
      <p className="mt-0.5 mb-4 text-sm text-muted">
        A candidate must have every required skill. Both kinds count towards the match percentage.
      </p>
      <div className="flex items-end gap-2">
        <Select
          label="Choose a skill"
          className="min-w-0 flex-1"
          value={selectedId}
          onChange={(event) => setSelectedId(event.target.value)}
        >
          <option value="">Select…</option>
          {available.map((option) => (
            <option key={option.id} value={option.id}>
              {option.name}
            </option>
          ))}
        </Select>
        <Button variant="secondary" disabled={!selectedId} onClick={add}>
          <Plus aria-hidden="true" />
          Add skill
        </Button>
      </div>
      {chosen.length === 0 ? (
        <p className="mt-3 rounded-md border border-line bg-sunken px-3.5 py-2.5 text-sm text-muted">
          No skills added yet.
        </p>
      ) : (
        <ul className="mt-3 border-t border-line">
          {chosen.map((skill) => (
            <li
              key={skill.skill_id}
              className="flex items-center gap-4 border-b border-line py-1.5"
            >
              <span className="min-w-0 flex-1 font-medium break-words">{skill.name}</span>
              <Checkbox
                aria-label={`${skill.name} is required`}
                checked={skill.is_required}
                onChange={(event) =>
                  onChange(
                    chosen.map((other) =>
                      other === skill ? { ...skill, is_required: event.target.checked } : other,
                    ),
                  )
                }
              >
                Required
              </Checkbox>
              <button
                type="button"
                aria-label={`Remove ${skill.name}`}
                title="Remove"
                onClick={() => onChange(chosen.filter((other) => other !== skill))}
                className="focus-ring grid size-8 cursor-pointer place-items-center rounded-md text-muted hover:bg-hover hover:text-ink max-md:size-10"
              >
                <X aria-hidden="true" className="size-4" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </fieldset>
  );
}
