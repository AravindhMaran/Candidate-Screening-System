import { useEffect, useEffectEvent, useState } from "react";

interface CountdownProps {
  /** When the time runs out, by this computer's clock. Worked out from the backend's time left. */
  endsAt: number;
  onEnd: () => void;
}

export function Countdown({ endsAt, onEnd }: CountdownProps) {
  const [now, setNow] = useState(Date.now);
  const end = useEffectEvent(onEnd);

  useEffect(() => {
    let hasEnded = false;
    const tick = () => {
      setNow(Date.now());
      if (!hasEnded && Date.now() >= endsAt) {
        hasEnded = true;
        end();
      }
    };
    tick();
    const timer = setInterval(tick, 500);
    return () => clearInterval(timer);
  }, [endsAt]);

  const seconds = Math.max(0, Math.ceil((endsAt - now) / 1000));
  const isLow = seconds <= 60;
  return (
    <p role="timer" className="flex shrink-0 items-baseline gap-2.5">
      <span className="text-sm text-muted">Time left</span>
      <span
        className={`text-[1.4375rem] leading-none font-bold tabular-nums ${isLow ? "text-bad" : ""}`}
      >
        {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}
      </span>
    </p>
  );
}
