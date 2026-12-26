import { type FormEvent, useState } from "react";

import { Button } from "@/components/Button";
import { FileInput } from "@/components/FileInput";
import { Message } from "@/components/Message";
import { useApply } from "@/features/applications/api/applications";
import { SampleFormat } from "@/features/applications/components/SampleFormat";
import type { Application } from "@/features/applications/types";
import { takeFile } from "@/utils/takeFile";

interface ApplyFormProps {
  openingId: number;
  onApplied: (application: Application) => void;
}

export function ApplyForm({ openingId, onApplied }: ApplyFormProps) {
  const [file, setFile] = useState<File | null>(null);
  const apply = useApply(openingId);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (file) apply.mutate(file, { onSuccess: onApplied });
  }

  return (
    <form onSubmit={submit} aria-label="Apply" className="space-y-5">
      <h2 className="section-title mb-1.5">Apply with your resume</h2>
      <SampleFormat />
      <FileInput
        label="Resume"
        prompt="Choose a PDF, or drop it here"
        hint="Up to 5 MB. You can apply for each opening once."
        fileName={file?.name}
        accept=".pdf,application/pdf"
        disabled={apply.isPending}
        onChange={async (event) => {
          const chosen = await takeFile(event.target);
          if (!chosen) return;
          apply.reset();
          setFile(chosen);
        }}
      />
      {apply.error && <Message kind="error">{apply.error.message}</Message>}
      <Button type="submit" className="w-full" disabled={!file || apply.isPending}>
        {apply.isPending ? "Reading your resume…" : "Submit application"}
      </Button>
    </form>
  );
}
