import { type FormEvent, useState } from "react";

import { Button, ButtonLink } from "@/components/Button";
import { FormBar } from "@/components/FormBar";
import { Input, TextArea } from "@/components/Input";
import { Message } from "@/components/Message";
import { useSaveOpening } from "@/features/openings/api/adminOpenings";
import { SkillPicker } from "@/features/openings/components/SkillPicker";
import type { AdminOpening } from "@/features/openings/types";

interface OpeningFormProps {
  /** Leave out to create a new opening. */
  opening?: AdminOpening;
  skillOptions: { id: number; name: string }[];
  onSaved: (id?: number) => void;
}

export function OpeningForm({ opening, skillOptions, onSaved }: OpeningFormProps) {
  const [title, setTitle] = useState(opening?.title ?? "");
  const [description, setDescription] = useState(opening?.description ?? "");
  const [minMatch, setMinMatch] = useState(String(opening?.min_match_percent ?? 60));
  const [passMark, setPassMark] = useState(String(opening?.pass_percent ?? 60));
  const [timeLimit, setTimeLimit] = useState(String(opening?.time_limit_minutes ?? 30));
  const [skills, setSkills] = useState(opening?.skills ?? []);
  const saveOpening = useSaveOpening(opening?.id);

  function save(event: FormEvent) {
    event.preventDefault();
    saveOpening.mutate(
      {
        title,
        description,
        min_match_percent: Number(minMatch),
        pass_percent: Number(passMark),
        time_limit_minutes: Number(timeLimit),
        skills: skills.map(({ skill_id, is_required }) => ({ skill_id, is_required })),
      },
      { onSuccess: (saved) => onSaved(opening?.id ?? saved?.id) },
    );
  }

  return (
    <form onSubmit={save} className="flex flex-1 flex-col bg-surface">
      <div className="grid grid-cols-1 flex-1 lg:grid-cols-2">
        <div className="gutter space-y-5 py-6">
          <h2 className="section-title">What candidates see</h2>
          <Input
            label="Job title"
            required
            maxLength={200}
            pattern=".*\S.*"
            title="Enter a job title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
          />
          <TextArea
            label="Description"
            required
            maxLength={10000}
            rows={12}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
        </div>
        <div className="gutter space-y-8 border-line py-6 max-lg:border-t lg:border-l">
          <SkillPicker options={skillOptions} chosen={skills} onChange={setSkills} />
          <fieldset className="min-w-0">
            <legend className="section-title mb-3">Matching and quiz</legend>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <Input
                label="Minimum match (%)"
                hint="Of all the skills above"
                type="number"
                required
                min={0}
                max={100}
                value={minMatch}
                onChange={(event) => setMinMatch(event.target.value)}
              />
              <Input
                label="Quiz pass mark (%)"
                hint="Candidates never see this"
                type="number"
                required
                min={0}
                max={100}
                value={passMark}
                onChange={(event) => setPassMark(event.target.value)}
              />
              <Input
                label="Quiz time limit (minutes)"
                type="number"
                required
                min={1}
                max={300}
                value={timeLimit}
                onChange={(event) => setTimeLimit(event.target.value)}
              />
            </div>
          </fieldset>
        </div>
      </div>
      {saveOpening.error && (
        <div className="gutter pb-4">
          <Message kind="error">{saveOpening.error.message}</Message>
        </div>
      )}
      <FormBar>
        <ButtonLink
          to="/admin/openings"
          state={opening && { openingId: opening.id }}
          variant="secondary"
        >
          Cancel
        </ButtonLink>
        <Button type="submit" disabled={saveOpening.isPending}>
          {opening ? "Save changes" : "Create draft"}
        </Button>
      </FormBar>
    </form>
  );
}
