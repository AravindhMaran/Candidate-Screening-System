import { Download } from "lucide-react";
import { type ChangeEvent, useState } from "react";

import { Button } from "@/components/Button";
import { FileInput } from "@/components/FileInput";
import { Message } from "@/components/Message";
import {
  TEMPLATE_URL,
  useImportQuestions,
  usePreviewImport,
} from "@/features/questions/api/questions";
import { QuestionCard } from "@/features/questions/components/QuestionCard";
import type { RowMessage } from "@/features/questions/types";
import { countOf } from "@/utils/countOf";
import { takeFile } from "@/utils/takeFile";

interface ImportQuestionsProps {
  openingId: number;
  /** How many questions an import would replace. */
  existingCount: number;
}

/** Choose a file, see what is in it, then confirm. */
export function ImportQuestions({ openingId, existingCount }: ImportQuestionsProps) {
  const [file, setFile] = useState<File | null>(null);
  const preview = usePreviewImport(openingId);
  const importQuestions = useImportQuestions(openingId);
  const found = preview.data;

  async function choose(event: ChangeEvent<HTMLInputElement>) {
    const chosen = await takeFile(event.target);
    if (!chosen) return;
    importQuestions.reset();
    setFile(chosen);
    preview.mutate(chosen);
  }

  function clear() {
    setFile(null);
    preview.reset();
  }

  return (
    <section aria-label="Import from Excel" className="gutter space-y-4 py-5">
      <div>
        <h2 className="section-title">Import from Excel</h2>
        <p className="mt-0.5 text-sm text-muted">
          Fill in the template, then choose it here. You will see what is in it before anything is
          saved.
        </p>
        <a
          href={TEMPLATE_URL}
          download
          className="focus-ring mt-2 inline-flex items-center gap-1.5 rounded-sm text-sm font-medium text-link hover:underline"
        >
          <Download aria-hidden="true" className="size-4" />
          Download our Excel template
        </a>
      </div>
      <FileInput
        label="Excel file"
        prompt="Choose an .xlsx file, or drop it here"
        fileName={file?.name}
        accept=".xlsx"
        disabled={preview.isPending || importQuestions.isPending}
        onChange={choose}
      />
      {preview.isPending && <p className="text-sm">Checking the file…</p>}
      {preview.error && <Message kind="error">{preview.error.message}</Message>}
      {importQuestions.error && <Message kind="error">{importQuestions.error.message}</Message>}
      {importQuestions.data && !found && (
        <Message kind="success">
          {countOf(importQuestions.data.length, "question")} imported.
        </Message>
      )}

      {file && found && (
        <div className="space-y-4 border-t border-line pt-4">
          <h3 className="section-title">
            {countOf(found.questions.length, "question")} in this file
          </h3>
          {found.errors.length > 0 && (
            <Message kind="error">
              <p className="font-semibold">
                {countOf(found.errors.length, "error")}. Fix the file, then choose it again.
              </p>
              <RowMessages items={found.errors} />
            </Message>
          )}
          {found.warnings.length > 0 && (
            <Message kind="warning">
              <p className="font-semibold">
                {countOf(found.warnings.length, "warning")}. Warnings do not stop an import.
              </p>
              <RowMessages items={found.warnings} />
            </Message>
          )}
          {found.questions.length > 0 && (
            <ul
              className="focus-ring max-h-96 overflow-y-auto rounded-md border border-line bg-surface px-3.5 pt-3.5"
              tabIndex={0}
              aria-label="Preview"
            >
              {found.questions.map((question) => (
                <QuestionCard
                  key={question.row}
                  number={`Row ${question.row}`}
                  text={question.question_text}
                  options={question.options}
                />
              ))}
            </ul>
          )}
          {found.errors.length === 0 && existingCount > 0 && (
            <Message kind="warning">
              Importing replaces the {countOf(existingCount, "question")} this opening has now.
            </Message>
          )}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" disabled={importQuestions.isPending} onClick={clear}>
              Cancel
            </Button>
            {found.errors.length === 0 && (
              <Button
                disabled={importQuestions.isPending}
                onClick={() => importQuestions.mutate(file, { onSuccess: clear })}
              >
                Import {countOf(found.questions.length, "question")}
              </Button>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

function RowMessages({ items }: { items: RowMessage[] }) {
  return (
    <ul className="mt-1.5 max-h-48 list-outside list-disc space-y-0.5 overflow-y-auto pl-4">
      {items.map(({ row, message }, index) => (
        <li key={index}>
          Row {row}: {message}
        </li>
      ))}
    </ul>
  );
}
