import { useEffect, useEffectEvent } from "react";

import type { RuleBreak } from "@/features/quiz/types";

/** A shorter absence, such as a pop-up from another program, is not counted. */
const ALLOWED_ABSENCE_MS = 2000;

/**
 * Watches for leaving the page, right-clicking, copying and pasting while a quiz is open.
 *
 * An absence is reported when the candidate comes back, so refreshing the page does not count.
 * The backend decides whether a report is a warning or ends the quiz.
 */
export function useRuleWatch(onRuleBreak: (type: RuleBreak) => void) {
  const report = useEffectEvent(onRuleBreak);

  useEffect(() => {
    let leftAt: number | null = null;

    const leave = () => {
      leftAt ??= Date.now();
    };
    const comeBack = () => {
      if (leftAt === null || document.hidden || !document.hasFocus()) return;
      const absence = Date.now() - leftAt;
      leftAt = null;
      if (absence > ALLOWED_ABSENCE_MS) report("left_page");
    };
    const onVisibilityChange = () => (document.hidden ? leave() : comeBack());
    const onContextMenu = (event: MouseEvent) => {
      event.preventDefault();
      // On a phone, holding a finger on the screen for too long is easily done by accident.
      const isTouch = "pointerType" in event && event.pointerType === "touch";
      if (!isTouch) report("right_click");
    };
    const onClipboard = (event: Event) => {
      event.preventDefault();
      report("copy_paste");
    };
    const preventDrag = (event: Event) => event.preventDefault();

    window.addEventListener("blur", leave);
    window.addEventListener("focus", comeBack);
    document.addEventListener("visibilitychange", onVisibilityChange);
    document.addEventListener("contextmenu", onContextMenu);
    document.addEventListener("copy", onClipboard);
    document.addEventListener("cut", onClipboard);
    document.addEventListener("paste", onClipboard);
    document.addEventListener("dragstart", preventDrag);
    return () => {
      window.removeEventListener("blur", leave);
      window.removeEventListener("focus", comeBack);
      document.removeEventListener("visibilitychange", onVisibilityChange);
      document.removeEventListener("contextmenu", onContextMenu);
      document.removeEventListener("copy", onClipboard);
      document.removeEventListener("cut", onClipboard);
      document.removeEventListener("paste", onClipboard);
      document.removeEventListener("dragstart", preventDrag);
    };
  }, []);
}
