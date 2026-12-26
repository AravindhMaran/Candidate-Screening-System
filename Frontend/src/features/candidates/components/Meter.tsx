interface MeterProps {
  percent: number;
  /** Where the line for the minimum is drawn. */
  minimum: number;
}

/** A picture of a percentage against the minimum. The numbers must be written next to it. */
export function Meter({ percent, minimum }: MeterProps) {
  return (
    <div aria-hidden="true" className="relative my-3 h-2 rounded-xs bg-hover">
      <div className="h-full rounded-xs bg-link" style={{ width: `${percent}%` }} />
      <div
        className="absolute -inset-y-1 w-0.5 -translate-x-1/2 bg-ink"
        style={{ left: `${minimum}%` }}
      />
    </div>
  );
}
