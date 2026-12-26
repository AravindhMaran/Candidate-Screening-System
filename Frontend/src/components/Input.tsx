import { ChevronDown, Search } from "lucide-react";
import { type ComponentProps, type ReactNode, useId } from "react";

const fieldStyle =
  "w-full rounded-md border border-field bg-control px-3 py-1.5 placeholder:text-muted focus:outline-2 focus:-outline-offset-1 focus:outline-link disabled:cursor-not-allowed disabled:opacity-55 max-md:py-2 max-md:text-[1rem]";

interface FieldProps {
  label: string;
  hint?: string;
  className?: string;
  children: (props: { id: string; className: string; "aria-describedby"?: string }) => ReactNode;
}

function Field({ label, hint, className = "", children }: FieldProps) {
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-semibold">
        {label}
      </label>
      {children({ id, className: fieldStyle, "aria-describedby": hintId })}
      {hint && (
        <p id={hintId} className="mt-1.5 text-sm text-muted">
          {hint}
        </p>
      )}
    </div>
  );
}

type WithLabel<T extends "input" | "textarea" | "select"> = ComponentProps<T> & {
  label: string;
  hint?: string;
};

export function Input({ label, hint, className, ...props }: WithLabel<"input">) {
  return (
    <Field label={label} hint={hint} className={className}>
      {(field) => <input {...field} {...props} />}
    </Field>
  );
}

export function TextArea({ label, hint, className, ...props }: WithLabel<"textarea">) {
  return (
    <Field label={label} hint={hint} className={className}>
      {(field) => <textarea {...field} {...props} />}
    </Field>
  );
}

export function Select({ label, hint, className, ...props }: WithLabel<"select">) {
  return (
    <Field label={label} hint={hint} className={className}>
      {(field) => (
        <div className="relative">
          <select {...field} {...props} className={`${field.className} appearance-none pr-9`} />
          <ChevronDown
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 text-muted"
          />
        </div>
      )}
    </Field>
  );
}

interface SearchInputProps {
  /** Also shown inside the empty box. */
  label: string;
  value: string;
  onChange: (value: string) => void;
}

export function SearchInput({ label, value, onChange }: SearchInputProps) {
  return (
    <div className="relative w-full sm:w-80">
      <Search
        aria-hidden="true"
        className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted"
      />
      <input
        type="search"
        aria-label={label}
        placeholder={label}
        className={`${fieldStyle} pl-9`}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}
