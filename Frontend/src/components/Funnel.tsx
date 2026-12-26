interface FunnelProps {
  /** What the bars are a share of. */
  total: number;
  steps: { label: string; value: number; note?: string }[];
}

/** How many are left after each step, with a bar for each. */
export function Funnel({ total, steps }: FunnelProps) {
  return (
    <dl>
      {steps.map(({ label, value, note }) => (
        <div
          key={label}
          className="grid grid-cols-[6.5rem_2.5rem_minmax(0,1fr)] items-center gap-x-3 border-b border-line py-2.5"
        >
          <dt>{label}</dt>
          <dd className="text-right font-semibold tabular-nums">{value}</dd>
          <dd aria-hidden="true" className="h-2 overflow-hidden rounded-xs bg-hover">
            <div
              className="h-full bg-link"
              style={{ width: `${total ? (value / total) * 100 : 0}%` }}
            />
          </dd>
          {note && <dd className="col-start-3 mt-1 text-sm text-muted">{note}</dd>}
        </div>
      ))}
    </dl>
  );
}
