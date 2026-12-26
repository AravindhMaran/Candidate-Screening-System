import { Moon, Sun } from "lucide-react";

import { useTheme } from "@/hooks/useTheme";

/** The label says what pressing it does. */
export function ThemeToggle() {
  const [theme, setTheme] = useTheme();
  const isDark = theme === "dark";
  const label = isDark ? "Light mode" : "Dark mode";
  const Icon = isDark ? Sun : Moon;
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={() => setTheme(isDark ? "light" : "dark")}
      className="focus-ring grid size-9 cursor-pointer place-items-center rounded-md text-muted hover:bg-hover hover:text-ink"
    >
      <Icon aria-hidden="true" className="size-4.5" />
    </button>
  );
}
