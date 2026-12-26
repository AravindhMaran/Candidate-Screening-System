import { FileUp } from "lucide-react";
import { type ComponentProps, useId } from "react";

interface FileInputProps extends Omit<ComponentProps<"input">, "type" | "className"> {
  label: string;
  /** What to choose, such as "Choose a PDF, or drop it here". */
  prompt: string;
  hint?: string;
  /** The chosen file, once there is one. */
  fileName?: string;
}

/** The real file input covers the whole box, so a file can be clicked for or dropped anywhere. */
export function FileInput({ label, prompt, hint, fileName, ...props }: FileInputProps) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-semibold">
        {label}
      </label>
      <div className="relative flex items-center gap-3.5 rounded-lg border border-dashed border-field bg-control px-4 py-4 hover:border-link hover:bg-hover has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-link has-disabled:opacity-55">
        <FileUp aria-hidden="true" className="size-5 shrink-0 text-link" />
        <div className="min-w-0 text-sm">
          {fileName && <p className="font-semibold break-words">{fileName}</p>}
          <p aria-hidden="true" className={fileName ? "text-muted" : "font-semibold"}>
            {fileName ? "Choose another file" : prompt}
          </p>
          {hint && (
            <p id={`${id}-hint`} className="text-muted">
              {hint}
            </p>
          )}
        </div>
        <input
          id={id}
          type="file"
          aria-describedby={hint && `${id}-hint`}
          className="absolute inset-0 size-full cursor-pointer opacity-0 disabled:cursor-not-allowed"
          {...props}
        />
      </div>
    </div>
  );
}
