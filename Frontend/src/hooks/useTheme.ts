import { useSyncExternalStore } from "react";

export type Theme = "light" | "dark";

/** The page itself remembers the theme. A script in index.html sets it before the first paint. */
const page = document.documentElement;

function currentTheme(): Theme {
  return page.dataset.theme === "dark" ? "dark" : "light";
}

function subscribe(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(page, { attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}

function setTheme(theme: Theme) {
  page.dataset.theme = theme;
  try {
    localStorage.setItem("theme", theme);
  } catch {
    // Storage is blocked, so the choice lasts until the page is closed.
  }
}

export function useTheme(): [Theme, (theme: Theme) => void] {
  return [useSyncExternalStore(subscribe, currentTheme), setTheme];
}
