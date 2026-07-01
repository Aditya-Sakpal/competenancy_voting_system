import { useEffect } from "react";

import { useTheme } from "@/hooks/useTheme";

/** Global keyboard shortcuts active across the app (currently: T = toggle theme). */
export function useGlobalShortcuts() {
  const { toggleTheme } = useTheme();

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      const tag = target?.tagName;
      // Ignore when the user is typing in a field.
      if (tag === "INPUT" || tag === "TEXTAREA" || target?.isContentEditable) return;
      if (event.key === "t" || event.key === "T") {
        toggleTheme();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [toggleTheme]);
}
