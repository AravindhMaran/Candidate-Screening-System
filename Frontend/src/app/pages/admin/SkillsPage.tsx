import { useQuery } from "@tanstack/react-query";
import { Plus, Tags } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/Button";
import { Empty } from "@/components/Empty";
import { SearchInput } from "@/components/Input";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { ShowDeleted } from "@/components/ShowDeleted";
import { skillsQuery } from "@/features/skills/api/skills";
import { SkillModal } from "@/features/skills/components/SkillModal";
import { SkillsTable } from "@/features/skills/components/SkillsTable";

export function SkillsPage() {
  const { data: skills, isPending, error, refetch } = useQuery(skillsQuery);
  const [search, setSearch] = useState("");
  const [showDeleted, setShowDeleted] = useState(false);
  const [isAdding, setIsAdding] = useState(false);

  const term = search.trim().toLowerCase();
  const matches = skills?.filter(
    (skill) =>
      (showDeleted || skill.is_active) &&
      [skill.name, ...skill.aliases].some((name) => name.toLowerCase().includes(term)),
  );

  return (
    <Page
      title="Skills"
      note="Resumes are searched for these names, including the other names of each skill."
      actions={
        <Button onClick={() => setIsAdding(true)}>
          <Plus aria-hidden="true" />
          Add skill
        </Button>
      }
    >
      <PageBody>
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
        {matches && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
              <SearchInput label="Search by any name" value={search} onChange={setSearch} />
              <ShowDeleted checked={showDeleted} onChange={setShowDeleted} />
            </div>
            {matches.length > 0 ? (
              <SkillsTable skills={matches} />
            ) : (
              <Empty icon={Tags}>
                {term ? `No skills to show for “${search.trim()}”.` : "No skills to show."}
              </Empty>
            )}
          </>
        )}
      </PageBody>
      {isAdding && <SkillModal onClose={() => setIsAdding(false)} />}
    </Page>
  );
}
