import type { ReactNode } from "react";

/*
 * On a phone each row becomes a small block, with every value under its own label. Changing how a
 * table is displayed makes some browsers forget that it is one, so the roles are written out.
 */

interface TableProps {
  /** The last one names the actions. It is only read out. */
  headings: string[];
  children: ReactNode;
}

export function Table({ headings, children }: TableProps) {
  return (
    <table role="table" className="w-full text-left max-md:block">
      <thead role="rowgroup" className="text-sm text-muted max-md:sr-only">
        <tr role="row" className="border-b border-edge">
          {headings.map((heading, index) => (
            <th
              key={heading}
              role="columnheader"
              scope="col"
              className="px-3 pb-2 font-medium whitespace-nowrap first:pl-0 last:pr-0"
            >
              {index === headings.length - 1 ? <span className="sr-only">{heading}</span> : heading}
            </th>
          ))}
        </tr>
      </thead>
      <tbody role="rowgroup" className="max-md:block max-md:border-t max-md:border-line">
        {children}
      </tbody>
    </table>
  );
}

/** Marks the row under the pointer a little past its text, so the words are not on the edge. */
const hover =
  "md:hover:bg-sunken md:hover:shadow-[-0.75rem_0_var(--color-sunken),0.75rem_0_var(--color-sunken)]";

export function Row({ children }: { children: ReactNode }) {
  return (
    <tr
      role="row"
      className={`relative border-b border-line max-md:grid max-md:grid-cols-2 max-md:gap-x-4 max-md:gap-y-3 max-md:py-4 ${hover}`}
    >
      {children}
    </tr>
  );
}

interface CellProps {
  /** The column's heading. Leave it out for the first cell and the actions. */
  label?: string;
  className?: string;
  /** Uses half the width on a phone, so two short cells without a label can share a line. */
  isHalf?: boolean;
  children: ReactNode;
}

export function Cell({ label, className = "", isHalf, children }: CellProps) {
  return (
    <td
      role="cell"
      data-label={label}
      className={`min-w-0 break-words max-md:p-0 md:px-3 md:py-2.5 md:first:pl-0 md:last:pr-0 ${
        label
          ? "max-md:before:block max-md:before:text-sm max-md:before:text-muted max-md:before:content-[attr(data-label)]"
          : isHalf
            ? ""
            : "max-md:col-span-2"
      } ${className}`}
    >
      {children}
    </td>
  );
}

/** The buttons at the end of a row. */
export function RowActions({ children }: { children: ReactNode }) {
  return <div className="flex items-center justify-end gap-1">{children}</div>;
}
